"""Second independent check of name detection: UlyssesNER-Br, bills and legislative
consultations from the Brazilian Chamber of Deputies (PROPOR 2022,
https://github.com/Convenio-Camara-dos-Deputados/ulyssesner-br-propor).

    python benchmarks/ulysses.py --download   # fetches the corpus into .data/ulysses
    python benchmarks/ulysses.py

It reads the original release (150 annotated documents), which keeps upper and lower case;
version 2 of the corpus is lowercased, and capitalisation is part of how names are found.

Only individual people (PESSOAindividual) count as names; job titles ("Presidente da
República") and groups ("motoristas") do not. brpii was never tuned on this corpus, so every
document is test data. The repository states no license: the script downloads the files for local
evaluation and nothing is redistributed or committed.
"""

from __future__ import annotations

import argparse
import sys
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from brpii.detect import scan

DATA = Path(__file__).resolve().parents[1] / ".data" / "ulysses"
ARCHIVE = (
    "https://raw.githubusercontent.com/Convenio-Camara-dos-Deputados/ulyssesner-br-propor/"
    "main/Corpora/PL_Corpus_byTypes_conll.zip"
)
PERSON = "PESSOAindividual"


def download() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    archive = DATA / "corpus.zip"
    urllib.request.urlretrieve(ARCHIVE, archive)
    with zipfile.ZipFile(archive) as zipped:
        members = [m for m in zipped.namelist() if m.endswith(".conll")]
        for member in members:
            (DATA / Path(member).name).write_bytes(zipped.read(member))
    archive.unlink()
    print(f"downloaded {len(members)} documents into {DATA}")


def read(path: Path) -> str:
    raw = path.read_bytes()
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp1252")


def load(path: Path) -> tuple[str, list[tuple[int, int]]]:
    """The document as text (tokens joined by spaces, one sentence per line) and the
    character spans of its individual person names."""
    parts: list[str] = []
    spans: list[tuple[int, int]] = []
    offset = 0
    current: list[int] | None = None

    def close() -> None:
        nonlocal current
        if current:
            spans.append((current[0], current[1]))
        current = None

    for line in read(path).splitlines():
        fields = line.split()
        if not fields:
            close()
            parts.append("\n")
            offset += 1
            continue
        token, tag = fields[0], fields[-1]
        if parts and parts[-1] != "\n":
            parts.append(" ")
            offset += 1
        start, end = offset, offset + len(token)
        if tag == f"B-{PERSON}" or (tag == f"I-{PERSON}" and current is None):
            close()
            current = [start, end]
        elif tag == f"I-{PERSON}" and current is not None:
            current[1] = end
        else:
            close()
        parts.append(token)
        offset = end
    close()
    return "".join(parts), spans


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true", help="fetch the corpus first")
    parser.add_argument("--data", type=Path, default=DATA, help="folder with the .conll files")
    parser.add_argument("--ner", action="store_true", help="also use the optional name model")
    args = parser.parse_args()
    if args.download:
        download()
    files = sorted(args.data.glob("*.conll"))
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
    print(f"UlyssesNER-Br: {len(files)} documents, {gold_total} individual person names.")
    print(f"  recall, whole name covered:   {100 * full / gold_total:.1f}%")
    print(f"  recall, at least partly:      {100 * partial / gold_total:.1f}%")
    precision = 100 * correct / found_total if found_total else 0.0
    print(f"  precision (name findings that are names): {precision:.1f}% of {found_total}")


if __name__ == "__main__":
    main()
