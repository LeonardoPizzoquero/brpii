"""Evaluator for lener-names.

Gates: static check, valid non-overlapping spans, at most MAX_SECONDS per split.
Score (maximize) = F1 of
- recall: person names covered entirely (masking half a name leaks the rest), and
- precision: findings that overlap a name and stay tight around it (at most a quarter of their
  non-space characters outside person names), so one huge span cannot cover everything.

Feedback is aggregate only (per document and per kind of error), never the text itself.
"""

from __future__ import annotations

import ast
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent
WORKER = HERE / "names_worker.py"
MAX_SECONDS = 120.0
WORKER_TIMEOUT_S = 240
MAX_SPAN = 150  # characters
MAX_OUTSIDE = 0.25  # share of a finding's non-space characters allowed outside person names

ALLOWED_IMPORTS = {
    "collections", "itertools", "heapq", "math", "bisect", "functools", "operator", "re",
    "unicodedata", "typing", "dataclasses", "array", "string", "difflib", "__future__",
    "brpii.detect", "brpii.lexicon",
}  # fmt: skip
BANNED_NAMES = {
    "open", "exec", "eval", "compile", "__import__", "globals", "locals", "vars", "__builtins__",
    "breakpoint", "input",
}  # fmt: skip
BANNED_ATTRIBUTES = {"io", "cli", "tables", "read_csv", "read_text", "read_bytes", "open"}
ALLOWED_DUNDERS = {"__init__", "__name__"}


def static_check(source: str) -> str | None:
    """Return why the candidate source is rejected, or None if it passes."""
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return f"syntax error: {exc}"
    for node in ast.walk(tree):
        if isinstance(node, ast.Import | ast.ImportFrom):
            modules = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            for module in modules:
                root = module.split(".")[0]
                if module not in ALLOWED_IMPORTS and root not in ALLOWED_IMPORTS:
                    allowed = ", ".join(sorted(ALLOWED_IMPORTS))
                    return f"import of {module!r} is not allowed (allowed: {allowed})"
        elif isinstance(node, ast.Name) and node.id in BANNED_NAMES:
            return f"use of {node.id!r} is not allowed"
        elif isinstance(node, ast.Attribute):
            attr = node.attr
            is_dunder = attr.startswith("__") and attr.endswith("__")
            if attr in BANNED_ATTRIBUTES or (is_dunder and attr not in ALLOWED_DUNDERS):
                return f"attribute access {attr!r} is not allowed"
    if "find_names" not in {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}:
        return "missing top-level function find_names(text)"
    return None


def _shape(text: str) -> str:
    letters = [c for c in text if c.isalpha()]
    if letters and all(c.isupper() for c in letters):
        case = "all caps"
    elif letters and all(c.islower() for c in letters):
        case = "lowercase"
    else:
        case = "mixed case"
    words = len(text.split())
    return f"{case}, {words if words < 3 else '3+'} word{'s' if words != 1 else ''}"


def _cover(length: int, spans: list[list[int]]) -> list[bool]:
    cover = [False] * length
    for start, end in spans:
        for k in range(start, end):
            cover[k] = True
    return cover


def _score_names(text: str, gold: list[list[int]], hit: list[bool]) -> Counter[str]:
    counts: Counter[str] = Counter()
    for start, end in gold:
        letters = [k for k in range(start, end) if not text[k].isspace()]
        if all(hit[k] for k in letters):
            counts["full"] += 1
        elif any(hit[k] for k in letters):
            counts[f"missed partly: {_shape(text[start:end])}"] += 1
        else:
            counts[f"missed: {_shape(text[start:end])}"] += 1
    return counts


def _score_findings(text: str, gold: list[list[int]], found: list[list[int]]) -> Counter[str]:
    inside = _cover(len(text), gold)
    counts: Counter[str] = Counter()
    for start, end in found:
        chars = [k for k in range(start, end) if not text[k].isspace()]
        outside = sum(not inside[k] for k in chars)
        overlaps = any(s < end and start < e for s, e in gold)
        if overlaps:
            counts["overlapping"] += 1
        if overlaps and chars and outside <= MAX_OUTSIDE * len(chars):
            counts["correct"] += 1
        elif overlaps:
            counts[f"wrong: too wide, {_shape(text[start:end])}"] += 1
        else:
            counts[f"wrong: not a name, {_shape(text[start:end])}"] += 1
    return counts


def score_document(text: str, gold: list[list[int]], found: list[list[int]]) -> Counter[str]:
    """Counts for one document, plus aggregate error kinds (no text leaves this function)."""
    counts: Counter[str] = Counter(gold=len(gold), found=len(found))
    counts.update(_score_names(text, gold, _cover(len(text), found)))
    counts.update(_score_findings(text, gold, found))
    return counts


def _valid_spans(spans: list[list[int]], length: int) -> str | None:
    previous_end = -1
    for start, end in sorted(spans):
        if not 0 <= start < end <= length:
            return "spans must satisfy 0 <= start < end <= len(text)"
        if end - start > MAX_SPAN:
            return f"spans may be at most {MAX_SPAN} characters long"
        if start < previous_end:
            return "spans must not overlap"
        previous_end = end
    return None


def evaluate(candidate: str, data_dir: str, split: str, workdir: str) -> dict[str, Any]:
    source = Path(candidate).read_text(encoding="utf-8")
    rejection = static_check(source)
    if rejection:
        return {"valid": False, "feedback": f"static check failed: {rejection}"}
    texts_dir = Path(data_dir) / split
    truth_dir = Path(data_dir) / "truth" / split
    proc = subprocess.run(
        [sys.executable, "-I", str(WORKER), candidate, str(texts_dir)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=workdir,
        timeout=WORKER_TIMEOUT_S,
        check=False,
    )
    lines = [line for line in proc.stdout.splitlines() if line.startswith("RESULT ")]
    if not lines:
        return {"valid": False, "feedback": f"find_names() crashed:\n{_redact(proc.stderr)[-1500:]}"}
    results = json.loads(lines[-1].removeprefix("RESULT "))

    totals: Counter[str] = Counter()
    seconds = 0.0
    documents: dict[str, dict[str, int]] = {}
    for path in sorted(texts_dir.glob("*.txt")):
        text = path.read_text(encoding="utf-8")
        gold = json.loads((truth_dir / f"{path.stem}.json").read_text(encoding="utf-8"))
        result = results.get(path.stem)
        if result is None:
            return {"valid": False, "feedback": f"{path.stem}: no result"}
        problem = _valid_spans(result["spans"], len(text))
        if problem:
            return {"valid": False, "feedback": f"{path.stem}: {problem}"}
        seconds += result["seconds"]
        counts = score_document(text, gold, result["spans"])
        totals.update(counts)
        documents[path.stem] = {
            "names": counts["gold"],
            "missed": counts["gold"] - counts["full"],
            "wrong": counts["found"] - counts["correct"],
        }
    if seconds > MAX_SECONDS:
        return {"valid": False, "feedback": f"took {seconds:.0f}s (max {MAX_SECONDS:.0f}s)"}

    recall = totals["full"] / totals["gold"] if totals["gold"] else 1.0
    precision = totals["correct"] / totals["found"] if totals["found"] else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    loose = totals["overlapping"] / totals["found"] if totals["found"] else 1.0
    feedback = [
        f"F1 {f1:.5f} (whole-name recall {recall:.5f}, tight precision {precision:.5f}, "
        f"overlap precision {loose:.5f}; {totals['gold']} names, {totals['found']} findings, {seconds:.1f}s)"
    ]
    feedback += [
        f"  {name}: {d['names']} names, {d['missed']} missed, {d['wrong']} wrong"
        for name, d in documents.items()
    ]
    kinds = Counter({k: v for k, v in totals.items() if k.startswith(("missed", "wrong"))})
    feedback += [f"  {count:5d}  {kind}" for kind, count in kinds.most_common()]
    return {
        "valid": True,
        "score": round(f1, 6),
        "metrics": {
            "recall": recall,
            "precision": precision,
            "overlap_precision": loose,
            "errors": dict(kinds),
        },
        "feedback": "\n".join(feedback),
    }


def _redact(stderr: str) -> str:
    """Keep stack frames and exception types; drop messages, which may quote the documents."""
    kept = []
    for line in stderr.strip().splitlines():
        if line.startswith((" ", "\t", "Traceback", "During handling", "The above exception")):
            kept.append(line)
        else:
            kept.append(line.split(":", 1)[0] + ": <message withheld: it may quote the text>")
    return "\n".join(kept)
