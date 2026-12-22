"""The optional name model, tested with a tiny tokenizer and network instead of the real one."""

from __future__ import annotations

import hashlib
from collections.abc import Iterator
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
onnx = pytest.importorskip("onnx")
ort = pytest.importorskip("onnxruntime")
tokenizers = pytest.importorskip("tokenizers")

from onnx import TensorProto, helper, numpy_helper  # noqa: E402

from brpii import mcp_server, ner, redact, scan  # noqa: E402
from brpii.cli import main  # noqa: E402
from brpii.tables import redact_table, scan_table  # noqa: E402

VOCABULARY = ["[UNK]", "[CLS]", "[SEP]", "Xylo", "##phon", "Qwerty", "disse", ",", "oi", "Maria", "Souza"]
PEOPLE = {"Xylo", "Qwerty", "Souza"}


def tiny_tokenizer() -> tokenizers.Tokenizer:
    model = tokenizers.models.WordPiece({w: i for i, w in enumerate(VOCABULARY)}, unk_token="[UNK]")
    tokenizer = tokenizers.Tokenizer(model)
    tokenizer.pre_tokenizer = tokenizers.pre_tokenizers.BertPreTokenizer()
    return tokenizer


def tiny_scores(pieces: list[int]) -> list[float]:
    assert len(pieces) <= ner.WINDOW
    return [0.99 if VOCABULARY[p] in PEOPLE else 0.01 for p in pieces]


@pytest.fixture
def tiny(monkeypatch: pytest.MonkeyPatch) -> Iterator[ner.NameModel]:
    model = ner.NameModel(tiny_tokenizer(), tiny_scores)
    monkeypatch.setattr(ner, "_load", lambda folder: model)
    yield model
    mcp_server.options["ner"] = False


def tiny_network() -> onnx.ModelProto:
    """logits = one-hot(piece) x int8 weights; piece 0 is nobody and piece 1 starts a name."""
    weights = np.array(
        [[127, -128, -128], [-128, 127, -128], [127, -128, -128], [127, -128, -128]], dtype=np.int8
    )
    nodes = [
        helper.make_node("OneHot", ["input_ids", "depth", "on_off"], ["hot64"], axis=-1),
        helper.make_node("Cast", ["hot64"], ["hot"], to=TensorProto.UINT8),
        helper.make_node("MatMulInteger", ["hot", "w", "hot_zero", "w_zero"], ["product"]),
        helper.make_node("Cast", ["product"], ["logits"], to=TensorProto.FLOAT),
        helper.make_node("Identity", ["attention_mask"], ["mask"]),
    ]
    constants = {
        "depth": np.array(4, dtype=np.int64),
        "on_off": np.array([0, 1], dtype=np.int64),
        "w": weights,
        "hot_zero": np.array(0, dtype=np.uint8),
        "w_zero": np.array(0, dtype=np.int8),
    }
    inputs = [
        helper.make_tensor_value_info(n, TensorProto.INT64, [1, None])
        for n in ("input_ids", "attention_mask")
    ]
    outputs = [
        helper.make_tensor_value_info("logits", TensorProto.FLOAT, None),
        helper.make_tensor_value_info("mask", TensorProto.INT64, None),
    ]
    initializers = [numpy_helper.from_array(v, k) for k, v in constants.items()]
    graph = helper.make_graph(nodes, "tiny", inputs, outputs, initializers)
    return helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)], ir_version=8)


def test_model_finds_names_the_rules_miss(tiny: ner.NameModel) -> None:
    text = "oi, Xylophon Qwerty, disse\nQwerty"
    assert not scan(text, ["name"])
    found = scan(text, ner=True)
    assert [f.text for f in found] == ["Xylophon Qwerty", "Qwerty"]
    assert {f.reason for f in found} == {"language model"}
    assert all(f.confidence == ner.MAX_CONFIDENCE for f in found)
    assert not scan(text, ["cpf"], ner=True)
    assert not scan(text, ner=True, min_confidence=0.9)


def test_overlapping_names_become_one(tiny: ner.NameModel) -> None:
    (alone,) = scan("Maria Souza disse", ["name"])
    (joined,) = scan("Maria Souza Qwerty disse", ["name"], ner=True)
    assert joined.text == "Maria Souza Qwerty"
    assert joined.confidence >= alone.confidence
    assert "language model" in joined.reason
    assert alone.reason in joined.reason


def test_long_texts_are_read_in_windows(tiny: ner.NameModel) -> None:
    text = "\n".join(["oi disse " * 40 + "Xylophon"] * 9) + "\n" + "oi " * 700 + "Qwerty"
    names = tiny.find(text)
    assert [text[n.start : n.end] for n in names] == ["Xylophon"] * 9 + ["Qwerty"]
    assert tiny.find("") == []


def test_every_entry_point_can_use_the_model(
    tiny: ner.NameModel, capsys: pytest.CaptureFixture[str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert redact("oi Xylophon", ner=True).text == "oi [NAME]"
    rows = [{"obs": "oi Xylophon"}]
    assert redact_table(rows, ner=True) == [{"obs": "oi [NAME]"}]
    assert scan_table(rows, ner=True)[0].flagged == 1
    path = tmp_path / "message.txt"
    path.write_text("oi Xylophon", encoding="utf-8")
    assert main(["redact", str(path), "--ner"]) == 0
    assert capsys.readouterr().out == "oi [NAME]"
    monkeypatch.setattr(mcp_server.mcp, "run", lambda: None)
    assert mcp_server.mask_personal_data("oi Xylophon")["masked"] == 0
    assert main(["mcp", "--ner"]) == 0
    assert mcp_server.mask_personal_data("oi Xylophon")["masked"] == 1


def test_uint8_weights_give_the_same_answers() -> None:
    model = tiny_network()
    ids = np.array([[0, 1, 1, 0]], dtype=np.int64)
    feed = {"input_ids": ids, "attention_mask": np.ones_like(ids)}
    before = ort.InferenceSession(model.SerializeToString()).run(None, feed)[0]
    ner.to_uint8(model)
    kinds = {t.name: t.data_type for t in model.graph.initializer}
    assert kinds["w"] == kinds["w_zero"] == TensorProto.UINT8
    after = ort.InferenceSession(model.SerializeToString()).run(None, feed)[0]
    assert (before == after).all()


@pytest.fixture
def published(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A folder that stands for the model's page, holding a network that calls every "Ana" a name."""
    source = tmp_path / "source"
    source.mkdir()
    onnx.save(tiny_network(), str(source / "model.onnx"))
    vocabulary = {"[UNK]": 0, "Ana": 1, "[CLS]": 2, "[SEP]": 3}
    tokenizer = tokenizers.Tokenizer(tokenizers.models.WordPiece(vocabulary, unk_token="[UNK]"))
    tokenizer.pre_tokenizer = tokenizers.pre_tokenizers.BertPreTokenizer()
    tokenizer.save(str(source / "tokenizer.json"))
    hashes = {n: hashlib.sha256((source / n).read_bytes()).hexdigest() for n in ner.SHA256}
    monkeypatch.setattr(ner, "SHA256", hashes)
    monkeypatch.setattr(ner, "URL", source.as_uri() + "/")
    monkeypatch.setattr(ner, "SELF_CHECK", "oi Ana")
    monkeypatch.setenv(ner.DIR_ENV, str(tmp_path / "installed"))
    ner._load.cache_clear()
    return source


def test_download_then_scan(published: Path, capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(ValueError, match="ner-download"):
        scan("oi Ana", ner=True)
    assert main(["ner-download"]) == 0
    assert "Name model ready" in capsys.readouterr().out
    assert [(n.start, n.end) for n in ner.find_names("oi Ana")] == [(3, 6)]
    assert sorted(p.name for p in ner.model_dir().iterdir()) == [ner.MODEL_FILE, "tokenizer.json"]


def test_tampered_download_installs_nothing(published: Path) -> None:
    (published / "model.onnx").write_bytes(b"something else")
    with pytest.raises(ValueError, match="hash"):
        ner.download()
    assert not list(ner.model_dir().iterdir())


def test_model_that_sees_nothing_is_refused(published: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    ner.download()
    monkeypatch.setattr(ner, "SELF_CHECK", "oi")
    with pytest.raises(ValueError, match="does not work on this computer"):
        ner.find_names("oi Ana")


def test_missing_packages_say_what_to_install(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setitem(__import__("sys").modules, "onnx", None)
    monkeypatch.setitem(__import__("sys").modules, "onnxruntime", None)
    ner._load.cache_clear()
    for action in (lambda: ner.download(tmp_path), lambda: ner.find_names("oi")):
        with pytest.raises(ValueError, match="brpii\\[ner\\]"):
            action()


def test_default_folder(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(ner.DIR_ENV, raising=False)
    assert ner.model_dir().parent.name == "brpii"
