"""Spreadsheets: scan and mask every cell, reading each one with its column name as context
(a column called "CPF" or "Telefone" says what its numbers are). Columns named like a name or
an address are flagged even when a cell holds a single first name or a street without number."""

from __future__ import annotations

import csv
import io
import secrets
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from brpii.detect import DEFAULT_MIN_CONFIDENCE, Finding, scan
from brpii.lexicon import fold
from brpii.redact import LABELS, STYLES, mask_value

NAME_COLUMNS = frozenset(
    {"nome", "name", "nome completo", "cliente", "paciente", "titular", "responsavel", "aluno"}
)
ADDRESS_COLUMNS = frozenset({"endereco", "logradouro", "rua", "address", "endereco completo"})


@dataclass
class ColumnReport:
    column: str
    cells: int  # non-empty cells
    flagged: int  # cells with at least one finding
    kinds: dict[str, int] = field(default_factory=dict)

    @property
    def share(self) -> float:
        return self.flagged / self.cells if self.cells else 0.0


def scan_cell(
    column: str,
    value: str,
    kinds: Sequence[str] | None = None,
    min_confidence: float = DEFAULT_MIN_CONFIDENCE,
    *,
    ner: bool = False,
) -> list[Finding]:
    """Findings in one cell, with the column name read as the context right before it."""
    if not value.strip():
        return []
    prefix = f"{column}: "
    findings = [
        Finding(f.kind, f.start - len(prefix), f.end - len(prefix), f.text, f.confidence, f.reason)
        for f in scan(prefix + value, kinds, min_confidence, ner=ner)
        if f.start >= len(prefix)
    ]
    wanted = set(kinds) if kinds else None
    header = fold(column).strip().replace("_", " ")
    for kind, columns, reason in (
        ("name", NAME_COLUMNS, "cell in a name column"),
        ("address", ADDRESS_COLUMNS, "cell in an address column"),
    ):
        if header in columns and not findings and (wanted is None or kind in wanted):
            text = value.strip()
            start = value.index(text)
            findings.append(Finding(kind, start, start + len(text), text, 0.8, reason))
    return findings


def scan_table(
    rows: Sequence[dict[str, str]],
    kinds: Sequence[str] | None = None,
    min_confidence: float = DEFAULT_MIN_CONFIDENCE,
    *,
    ner: bool = False,
) -> list[ColumnReport]:
    """One report per column: how many cells hold personal data, and of which kinds."""
    columns = list(rows[0]) if rows else []
    reports = []
    for column in columns:
        counts: Counter[str] = Counter()
        cells = flagged = 0
        for row in rows:
            value = row.get(column) or ""
            if not value.strip():
                continue
            cells += 1
            found = scan_cell(column, value, kinds, min_confidence, ner=ner)
            if found:
                flagged += 1
                counts.update(f.kind for f in found)
        reports.append(ColumnReport(column, cells, flagged, dict(counts.most_common())))
    return reports


def redact_table(
    rows: Sequence[dict[str, str]],
    style: str = "label",
    *,
    kinds: Sequence[str] | None = None,
    min_confidence: float = DEFAULT_MIN_CONFIDENCE,
    key: str | None = None,
    lang: str = "en",
    ner: bool = False,
) -> list[dict[str, str]]:
    """The same table with every finding masked. Pseudonyms are consistent across cells and,
    with the same ``key``, across files: a CPF gets the same fake wherever it appears."""
    if style not in STYLES:
        raise ValueError(f"unknown style {style!r}; choose from {', '.join(STYLES)}")
    labels = LABELS.get(lang, LABELS["en"])
    secret = (key or secrets.token_hex(16)).encode()
    out = []
    for row in rows:
        new_row = {}
        for column, raw in row.items():
            value = raw or ""
            pieces, last = [], 0
            for f in scan_cell(column, value, kinds, min_confidence, ner=ner):
                pieces.append(value[last : f.start])
                pieces.append(mask_value(f, style, labels, secret))
                last = f.end
            pieces.append(value[last:])
            new_row[column] = "".join(pieces)
        out.append(new_row)
    return out


def read_csv(path: Path) -> tuple[list[dict[str, str]], str]:
    """Rows of a CSV with a header row; the delimiter (`,` or `;`) is detected."""
    text = path.read_text(encoding="utf-8-sig")
    first = text.split("\n", 1)[0]
    delimiter = ";" if first.count(";") > first.count(",") else ","
    return list(csv.DictReader(io.StringIO(text), delimiter=delimiter)), delimiter


def to_csv(rows: Sequence[dict[str, str]], delimiter: str = ",") -> str:
    if not rows:
        return ""
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), delimiter=delimiter, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()
