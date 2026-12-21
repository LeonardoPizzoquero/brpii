"""The lener-names evaluator, exercised on fictional documents (LeNER-Br is never needed in tests)."""

import importlib.util
import json
from pathlib import Path
from types import ModuleType

import pytest

PROBLEM = Path(__file__).resolve().parents[1] / "evolab" / "lener-names"
TEXT = "O relator Joaquim Benedito Prates votou .\nA ré MARIA APARECIDA DA SILVA recorreu ."


def load(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(f"lener_{name}", PROBLEM / f"{name}.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def data_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = tmp_path_factory.mktemp("lener-like")
    (root / "dev").mkdir()
    (root / "truth" / "dev").mkdir(parents=True)
    names = ["Joaquim Benedito Prates", "MARIA APARECIDA DA SILVA"]
    spans = [[TEXT.index(n), TEXT.index(n) + len(n)] for n in names]
    (root / "dev" / "doc.txt").write_text(TEXT, encoding="utf-8")
    (root / "truth" / "dev" / "doc.json").write_text(json.dumps(spans), encoding="utf-8")
    return root


def run(data_dir: Path, tmp_path: Path, source: str) -> dict[str, object]:
    candidate = tmp_path / "candidate.py"
    candidate.write_text(source, encoding="utf-8")
    result: dict[str, object] = load("evaluator").evaluate(
        str(candidate), str(data_dir), "dev", str(tmp_path)
    )
    return result


def test_baseline_finds_both_names(data_dir: Path, tmp_path: Path) -> None:
    result = run(data_dir, tmp_path, (PROBLEM / "baseline.py").read_text(encoding="utf-8"))
    assert result["valid"], result["feedback"]
    assert result["score"] == 1.0
    assert "doc: 2 names, 0 missed, 0 wrong" in str(result["feedback"])


def test_one_huge_span_is_not_precise(data_dir: Path, tmp_path: Path) -> None:
    source = "def find_names(text):\n    return [(0, 40), (41, len(text))]\n"
    result = run(data_dir, tmp_path, source)
    assert result["valid"], result["feedback"]
    assert result["metrics"]["precision"] == 0.0  # type: ignore[index]
    assert "wrong: too wide" in str(result["feedback"])


def test_half_a_name_is_a_miss(data_dir: Path, tmp_path: Path) -> None:
    start = TEXT.index("Joaquim")
    source = f"def find_names(text):\n    return [({start}, {start + 7})]\n"
    result = run(data_dir, tmp_path, source)
    assert result["metrics"]["recall"] == 0.0  # type: ignore[index]
    assert "missed partly" in str(result["feedback"])
    assert "Joaquim" not in str(result["feedback"])


@pytest.mark.parametrize(
    ("source", "reason"),
    [
        ("import os\ndef find_names(t):\n    return []\n", "import of 'os'"),
        ("import brpii.tables\ndef find_names(t):\n    return []\n", "import of 'brpii.tables'"),
        ("def find_names(t):\n    open('x')\n    return []\n", "'open'"),
        ("def find_names(t):\n    return [(5, 2)]\n", "0 <= start < end"),
        ("def find_names(t):\n    return [(0, 10), (5, 12)]\n", "must not overlap"),
        ("def find_names(t):\n    return [(0, 160)]\n", "at most 150"),
        ("def find_names(t):\n    raise RuntimeError('MARIA')\n", "withheld"),
        ("def names(t):\n    return []\n", "missing top-level function"),
    ],
)
def test_bad_candidates_are_rejected(data_dir: Path, tmp_path: Path, source: str, reason: str) -> None:
    if "160" in source:
        (data_dir / "dev" / "doc.txt").write_text(TEXT * 3, encoding="utf-8")
    result = run(data_dir, tmp_path, source)
    (data_dir / "dev" / "doc.txt").write_text(TEXT, encoding="utf-8")
    assert not result["valid"]
    assert reason in str(result["feedback"])
