# AGENTS.md

Guidance for AI coding agents (and humans) working **on** this repository.
To **use** brpii as a tool, read [`llms.txt`](llms.txt) and the [skill](skills/brpii/SKILL.md).

## Project in one paragraph

brpii finds Brazilian personal data in text and spreadsheets (CPF, CNPJ, PIS, voter ID, SUS card,
payment card, phone, e-mail, CEP, plate, birth date, name, address), says why each finding was
flagged, and masks it with labels, partial masks or keyed pseudonyms that keep format and check
digits. It depends only on the standard library and [brmatch](https://github.com/LeonardoPizzoquero/brmatch)
(document validators, synthetic people); the name model is an optional extra (`ner`). It ships a CLI and an MCP server.

## Setup

```bash
python -m venv .venv && . .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[mcp,ner,dev]"
```

## Checks (all must pass before a commit)

| Command | What it checks |
|---|---|
| `ruff check .` | lint |
| `ruff format --check .` | formatting (run `ruff format .` to fix) |
| `mypy` | strict type checking of `src/brpii` |
| `pytest --cov` | tests; fails below 90% coverage |
| `python benchmarks/run.py` | generated messages: a regression check, run after any detector change |
| `python benchmarks/lener.py --download` | names on real documents (LeNER-Br); see the rules below |
| `python benchmarks/ulysses.py --download` | names on a second corpus (UlyssesNER-Br bills), never tuned on |

CI runs lint and types on Python 3.13, and tests on Linux and Windows with Python 3.11 and 3.13,
and on macOS with Python 3.13 only.

## Layout

| Path | Contents |
|---|---|
| `src/brpii/detect.py` | detectors, check digits, context words, overlap resolution, `scan` |
| `src/brpii/names.py` | person names: where a name starts, which words it takes, what is a place or a thing instead |
| `src/brpii/ner.py` | optional name model: pinned download, int8 to uint8 conversion, windows; joined to the rules in `scan` |
| `evolab/lener-names/` | evolab problem for the name detector, with the results of each round |
| `src/brpii/lexicon.py` | first names, surnames, particles, context words, place, role and institution words |
| `src/brpii/redact.py` | `label`, `partial` and `pseudonym` masks, `redact` |
| `src/brpii/tables.py` | per-cell scanning with the column name as context; CSV in and out |
| `src/brpii/cli.py`, `mcp_server.py` | CLI and MCP tools |
| `benchmarks/run.py` | generated messages with hard negatives, against the usual regular expressions |
| `benchmarks/lener.py` | LeNER-Br person names; data is downloaded to `.data/`, never committed |
| `benchmarks/ulysses.py` | UlyssesNER-Br individual people; same rules, no license stated, never redistributed |

## Conventions

- **English only in code**; Portuguese only as data (lexicons, context words, labels in
  `LABELS["pt-BR"]`, CLI messages) and in `README.pt-BR.md`.
- **No real personal data in the repository**, ever: tests use public example documents
  (CPF 529.982.247-25, CNPJ 12.ABC.345/01DE-35, the Visa test card) or numbers generated in the
  test. LeNER-Br and UlyssesNER-Br stay in `.data/`.
- **Every finding has a reason.** New detectors validate check digits when the document has them.
- **Benchmark honesty**: tune name rules on LeNER-Br's `dev` and `train` sets only. The `test`
  set is for reporting; never read its errors. Say in the README how many times it was measured.
  UlyssesNER-Br is never used for tuning at all: it only confirms that a change generalises.
- **No surprise network access**: only `brpii ner-download` may connect. The other commands work offline.
- **Privacy by default**: the CLI masks values in its own reports unless `--show-values`.
- Types: full annotations; `mypy --strict` must pass. Conventional Commits.

## Definition of done

1. All checks above pass. 2. New behaviour has tests; fixes have a regression test.
3. README (both languages), `llms.txt` and the skill updated if the CLI or MCP surface changed.
