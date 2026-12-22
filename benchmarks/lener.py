"""Independent check of name detection on LeNER-Br, real Brazilian legal documents annotated by
researchers at the University of Brasília (MIT license, https://github.com/peluz/lener-br).

    python benchmarks/lener.py --download     # fetches the 10 test documents into .data/lener
    python benchmarks/lener.py

Only person names (PESSOA) are annotated there, so this measures the hardest detector on text
brpii was never tuned on. The documents stay local; nothing is committed.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from brpii.detect import scan

DATA = Path(__file__).resolve().parents[1] / ".data" / "lener"
API = "https://api.github.com/repos/peluz/lener-br/contents/leNER-Br/test"
RAW = "https://raw.githubusercontent.com/peluz/lener-br/master/leNER-Br/test/"


def download() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(API) as response:
        names = [item["name"] for item in json.load(response) if item["name"].endswith(".conll")]
    names.remove("test.conll")  # the ten documents again, in one file
    for name in names:
        urllib.request.urlretrieve(RAW + name, DATA / name)
    print(f"downloaded {len(names)} documents into {DATA}")


def load(path: Path) -> tuple[str, list[tuple[int, int]]]:
    """The document as text (tokens joined by spaces, one sentence per line) and the
    character spans of its person names."""
    text_parts: list[str] = []
    spans: list[tuple[int, int]] = []
    offset = 0
    current: list[int] | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            if current:
                spans.append((current[0], current[1]))
                current = None
            text_parts.append("\n")
            offset += 1
            continue
        token, tag = line.rsplit(" ", 1)
        if text_parts and text_parts[-1] != "\n":
            text_parts.append(" ")
            offset += 1
        start, end = offset, offset + len(token)
        if tag == "B-PESSOA" or (tag == "I-PESSOA" and current is None):
            if current:
                spans.append((current[0], current[1]))
            current = [start, end]
        elif tag == "I-PESSOA" and current is not None:
            current[1] = end
        elif current:
            spans.append((current[0], current[1]))
            current = None
        text_parts.append(token)
        offset = end
    if current:
        spans.append((current[0], current[1]))
    return "".join(text_parts), spans


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true", help="fetch the test documents first")
    parser.add_argument("--data", type=Path, default=DATA, help="folder with the .conll files")
    parser.add_argument("--ner", action="store_true", help="also use the optional name model")
    args = parser.parse_args()
    if args.download:
        download()
    # test.conll repeats every document of the set: counting it would double every number
    files = sorted(p for p in args.data.glob("*.conll") if p.stem not in ("dev", "train", "test"))
    if not files:
        raise SystemExit(f"no .conll files in {args.data}; run with --download")
    gold_total = full = partial = found_total = correct = 0
    for path in files:
        text, gold = load(path)
        found = [(f.start, f.end) for f in scan(text, kinds=["name"], ner=args.ner)]
        gold_total += len(gold)
        found_total += len(found)
        for start, end in gold:
            if any(s < end and start < e for s, e in found):
                partial += 1
            if all(text[i].isspace() or any(s <= i < e for s, e in found) for i in range(start, end)):
                full += 1
        correct += sum(any(s < end and start < e for start, end in gold) for s, e in found)
    print(f"LeNER-Br ({args.data.name}): {len(files)} documents, {gold_total} person names.")
    print(f"  recall, whole name covered:   {100 * full / gold_total:.1f}%")
    print(f"  recall, at least partly:      {100 * partial / gold_total:.1f}%")
    print(f"  precision (name findings that are names): {100 * correct / found_total:.1f}% of {found_total}")


if __name__ == "__main__":
    main()
