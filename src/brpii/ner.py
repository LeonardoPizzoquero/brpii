"""Optional second opinion on person names: a small neural model next to the rules.

The rules in ``brpii.names`` need a known name, a title or a label. A model reads the sentence
instead, so it also finds rare and foreign names. The two miss different names, and their union
is what ``scan(text, ner=True)`` uses.

The model is ``inples-tech/anonimato-ner-ptbr`` (Apache-2.0): BERTimbau trained on LeNER-Br and
synthetic documents, 110 MB, no GPU. It is fetched only by ``download()`` (``brpii ner-download``),
pinned to one revision and checked by hash. After that everything runs offline: the text never
leaves the computer.
"""

from __future__ import annotations

import hashlib
import os
import tempfile
import urllib.request
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

REPOSITORY = "inples-tech/anonimato-ner-ptbr"
REVISION = "e55b0a26470a8525387ad9172e1dab24c390e80b"
URL = f"https://huggingface.co/{REPOSITORY}/resolve/{REVISION}/"
SHA256 = {
    "tokenizer.json": "bcc8fe4209dffce14189a4319759f834e84c7df0a0bee8bfc6b576d4e2c6d387",
    "model.onnx": "c5d83274c636d3f589457d8af6c4966cfb583e82589cf90843a4281bfb4bb4fd",
}
MODEL_FILE = "model-uint8.onnx"
DIR_ENV = "BRPII_MODEL_DIR"
PERSON_LABELS = [1, 2]  # B-PESSOA, I-PESSOA
WINDOW = 256  # word pieces read at a time
THRESHOLD = 0.5
MAX_CONFIDENCE = 0.85  # below an address (0.9): "Rua Maria Antônia, 294" stays an address
SELF_CHECK = "O apelante José Carlos da Silva mora em Campinas."
INSTALL = 'the name model needs extra packages: pip install "brpii[ner]"'

Predict = Callable[[list[int]], list[float]]


@dataclass(frozen=True)
class ModelName:
    start: int
    end: int
    confidence: float


@dataclass(frozen=True)
class Word:
    """A word or punctuation mark: where it is, its line and its word pieces."""

    start: int
    end: int
    line: int
    pieces: tuple[int, ...]


def model_dir() -> Path:
    """Where the model is kept: ``$BRPII_MODEL_DIR`` or a folder in the user's cache."""
    chosen = os.environ.get(DIR_ENV)
    return Path(chosen) if chosen else Path.home() / ".cache" / "brpii" / f"ner-{REVISION[:8]}"


def to_uint8(model: Any) -> None:
    """Move int8 weights to uint8, in place: the same numbers with the zero point shifted by 128.

    Processors without VNNI instructions add pairs of int8 products in 16 bits, which overflows
    silently. There the published file answers "no name" to everything.
    """
    import numpy as np  # noqa: PLC0415 - optional dependency
    from onnx import numpy_helper  # noqa: PLC0415

    constants = {tensor.name: tensor for tensor in model.graph.initializer}
    weights = {
        tuple(node.input[i] for i in (1, 3))
        for node in model.graph.node
        if node.op_type == "MatMulInteger" and len(node.input) == 4 and node.input[1] in constants
    }
    for name in sorted({name for pair in weights for name in pair}):
        values = numpy_helper.to_array(constants[name])
        if values.dtype == np.int8:
            shifted = (values.astype(np.int16) + 128).astype(np.uint8)
            constants[name].CopyFrom(numpy_helper.from_array(shifted, name))


def download(folder: Path | None = None) -> Path:
    """Fetch the pinned model, check its hash and prepare it for any processor."""
    try:
        import onnx  # noqa: PLC0415 - optional dependency
    except ImportError as exc:
        raise ValueError(INSTALL) from exc
    target = folder or model_dir()
    target.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target) as temporary:
        fetched = {}
        for name, expected in SHA256.items():
            path = Path(temporary) / name
            urllib.request.urlretrieve(URL + name, path)
            if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                raise ValueError(f"{name} does not match the expected hash; nothing was installed")
            fetched[name] = path
        model = onnx.load(str(fetched["model.onnx"]))
        to_uint8(model)
        prepared = Path(temporary) / MODEL_FILE
        onnx.save(model, str(prepared))
        fetched["tokenizer.json"].replace(target / "tokenizer.json")
        prepared.replace(target / MODEL_FILE)
    _load.cache_clear()
    return target


def _words(tokenizer: Any, text: str) -> Iterator[Word]:
    offset = 0
    for number, line in enumerate(text.split("\n")):
        encoding = tokenizer.encode(line, add_special_tokens=False)
        current: int | None = None
        start = end = 0
        pieces: list[int] = []
        for word_id, piece, (a, b) in zip(encoding.word_ids, encoding.ids, encoding.offsets, strict=True):
            if word_id != current and pieces:
                yield Word(offset + start, offset + end, number, tuple(pieces))
                pieces = []
            if not pieces:
                current, start = word_id, a
            pieces.append(piece)
            end = b
        if pieces:
            yield Word(offset + start, offset + end, number, tuple(pieces))
        offset += len(line) + 1


def _windows(words: list[Word]) -> Iterator[list[Word]]:
    """Whole lines together while they fit; a line longer than a window is cut between words."""
    lines: dict[int, list[Word]] = {}
    for word in words:
        lines.setdefault(word.line, []).append(word)
    window: list[Word] = []
    size = 0
    for line in lines.values():
        if window and size + sum(len(w.pieces) for w in line) > WINDOW:
            yield window
            window, size = [], 0
        for word in line:
            if window and size + len(word.pieces) > WINDOW:
                yield window
                window, size = [], 0
            window.append(word)
            size += len(word.pieces)
    if window:
        yield window


class NameModel:
    """Finds names with a tokenizer and a function that scores word pieces."""

    def __init__(self, tokenizer: Any, predict: Predict) -> None:
        self.tokenizer = tokenizer
        self.predict = predict

    def find(self, text: str) -> list[ModelName]:
        """Runs of person words on one line. A word is a person if its first piece is."""
        runs: list[tuple[list[Word], list[float]]] = []
        for window in _windows(list(_words(self.tokenizer, text))):
            scores = self.predict([piece for word in window for piece in word.pieces])
            position = 0
            for word in window:
                score = scores[position]
                position += len(word.pieces)
                if score < THRESHOLD:
                    continue
                if runs:
                    last = runs[-1][0][-1]
                    if last.line == word.line and not text[last.end : word.start].strip():
                        runs[-1][0].append(word)
                        runs[-1][1].append(score)
                        continue
                runs.append(([word], [score]))
        return [
            ModelName(words[0].start, words[-1].end, min(MAX_CONFIDENCE, sum(scores) / len(scores)))
            for words, scores in runs
            if any(c.isalpha() for c in text[words[0].start : words[-1].end])
        ]


def _session_predict(session: Any, first: int, last: int) -> Predict:
    import numpy as np  # noqa: PLC0415 - optional dependency

    def predict(pieces: list[int]) -> list[float]:
        ids = np.array([[first, *pieces, last]], dtype=np.int64)
        logits = session.run(None, {"input_ids": ids, "attention_mask": np.ones_like(ids)})[0][0]
        odds = np.exp(logits - logits.max(axis=-1, keepdims=True))
        person = odds[:, PERSON_LABELS].sum(axis=-1) / odds.sum(axis=-1)
        return [float(p) for p in person[1:-1]]

    return predict


@cache
def _load(folder: Path) -> NameModel:
    try:
        import onnxruntime  # noqa: PLC0415 - optional dependency
        from tokenizers import Tokenizer  # noqa: PLC0415
    except ImportError as exc:
        raise ValueError(INSTALL) from exc
    if not (folder / MODEL_FILE).exists() or not (folder / "tokenizer.json").exists():
        raise ValueError("the name model is not installed; run: brpii ner-download (110 MB)")
    tokenizer: Any = Tokenizer.from_file(str(folder / "tokenizer.json"))
    tokenizer.no_truncation()
    tokenizer.no_padding()
    session = onnxruntime.InferenceSession(str(folder / MODEL_FILE), providers=["CPUExecutionProvider"])
    predict = _session_predict(session, tokenizer.token_to_id("[CLS]"), tokenizer.token_to_id("[SEP]"))
    model = NameModel(tokenizer, predict)
    if not model.find(SELF_CHECK):  # a silent failure here would leak every name it should find
        raise ValueError("the name model does not work on this computer; use brpii without it")
    return model


def find_names(text: str) -> list[ModelName]:
    """Person names the model sees in ``text``."""
    return _load(model_dir()).find(text)
