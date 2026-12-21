"""Build the dev and holdout splits from LeNER-Br (MIT license, https://github.com/peluz/lener-br).

dev:     LeNER-Br's dev and train documents (the sets brpii 0.1 was tuned on)
holdout: LeNER-Br's test documents (used only for reporting so far, never to pick rules)

Each document becomes ``<split>/<name>.txt`` (tokens joined by spaces, one sentence per line)
and ``truth/<split>/<name>.json`` (character spans of person names). The candidate's process
only ever reads the texts. Raw files are read from ``$LENER_DATA_DIR/<set>/`` if set, or
downloaded into ``data_dir/raw``; they stay local.
"""

from __future__ import annotations

import json
import os
import urllib.request
from pathlib import Path

API = "https://api.github.com/repos/peluz/lener-br/contents/leNER-Br/{name}"
RAW = "https://raw.githubusercontent.com/peluz/lener-br/master/leNER-Br/{name}/{file}"
SPLITS = {"dev": ("dev", "train"), "holdout": ("test",)}


def _raw_dir(data_dir: Path, name: str) -> Path:
    env = os.environ.get("LENER_DATA_DIR")
    folder = Path(env) / name if env else data_dir / "raw" / name
    if not any(folder.glob("*.conll")):
        folder.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(API.format(name=name)) as response:
            files = [item["name"] for item in json.load(response) if item["name"].endswith(".conll")]
        for file in files:
            urllib.request.urlretrieve(RAW.format(name=name, file=file), folder / file)
    return folder


def load(path: Path) -> tuple[str, list[tuple[int, int]]]:
    """The document as text and the character spans of its person names."""
    parts: list[str] = []
    spans: list[tuple[int, int]] = []
    offset = 0
    current: list[int] | None = None

    def close() -> None:
        nonlocal current
        if current:
            spans.append((current[0], current[1]))
        current = None

    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            close()
            parts.append("\n")
            offset += 1
            continue
        token, tag = line.rsplit(" ", 1)
        if parts and parts[-1] != "\n":
            parts.append(" ")
            offset += 1
        start, end = offset, offset + len(token)
        if tag == "B-PESSOA" or (tag == "I-PESSOA" and current is None):
            close()
            current = [start, end]
        elif tag == "I-PESSOA" and current is not None:
            current[1] = end
        else:
            close()
        parts.append(token)
        offset = end
    close()
    return "".join(parts), spans


def prepare(data_dir: Path) -> None:
    data_dir = Path(data_dir)
    for split, sets in SPLITS.items():
        texts = data_dir / split
        truth = data_dir / "truth" / split
        texts.mkdir(parents=True, exist_ok=True)
        truth.mkdir(parents=True, exist_ok=True)
        for name in sets:
            for path in sorted(_raw_dir(data_dir, name).glob("*.conll")):
                if path.stem == name:
                    continue  # dev.conll, train.conll, test.conll repeat every document of the set
                text, spans = load(path)
                stem = f"{name}-{path.stem}"
                (texts / f"{stem}.txt").write_text(text, encoding="utf-8")
                (truth / f"{stem}.json").write_text(json.dumps(spans), encoding="utf-8")
