# brpii

[![ci](https://github.com/LeonardoPizzoquero/brpii/actions/workflows/ci.yml/badge.svg)](https://github.com/LeonardoPizzoquero/brpii/actions/workflows/ci.yml)

**Find and mask Brazilian personal data in text and spreadsheets, before you share them or send
them to an AI.**

[Português](README.pt-BR.md)

Support tickets, spreadsheets and chat logs in Brazil are full of CPFs, phone numbers and names.
LGPD asks companies to protect them, and pasting them into a chatbot is the new way they leak.
Generic PII tools are built for English and miss what is specific here: CPF and CNPJ check
digits, the new alphanumeric CNPJ, `(11) 98765-4321`, CEPs, SUS cards, voter IDs, plates,
"Maria Aparecida da Silva" and "JOSE CARLOS DE OLIVEIRA FILHO".

brpii finds them and says **why**, and masks them in three styles:

```
$ brpii redact ticket.txt --style partial --lang pt-BR
Sou [NOME], CPF ***.982.247-**, tel (11) *****-4321, e-mail m***@gmail.com, [ENDERECO].
```

| Style | `CPF 529.982.247-25`, `Maria Aparecida da Silva` become |
|---|---|
| `label` | `[CPF]`, `[NAME]` (`[NOME]` with `--lang pt-BR`) |
| `partial` | `***.982.247-**` (the gov.br style), `[NAME]`; phones keep area code and last 4 digits |
| `pseudonym` | `135.387.118-52`, `Renata Mendes da Nunes`: fakes of the same kind and format, with **valid check digits**, derived from a secret key. The same value always gets the same fake, so joins between files still work |

## What it detects

| Kind | How |
|---|---|
| CPF, CNPJ (numeric and alphanumeric), PIS/NIS, voter ID (título), SUS card (CNS), payment card | format **and check digits**; a mistyped number labelled "CPF" is still flagged, with low confidence |
| phone, e-mail, CEP, vehicle plate (old and Mercosul), birth date | format, plus a context word for the ambiguous ones ("CEP", "placa", "nascimento") |
| person name | first-name and surname lexicons, capitalization, all-caps text, particles (da, dos, e), "Filho"; places, laws, institutions and titles stay out |
| address | street type, name and number, with complement |

Every finding has a confidence (0 to 1) and a reason. Words right before a number count:
"pedido", "protocolo" or "nota" lower it; "CPF:" or "tel." raise it. A label does not reach past
the end of its clause, so "CPF 529... Pedido 987..." keeps the order number out.

## Results

**Real documents, independent annotations.** Person names on the test set of
[LeNER-Br](https://github.com/peluz/lener-br) (Brazilian court documents annotated by the
University of Brasília, MIT license): 466 names in 11 documents brpii was never tuned on.

| | recall (whole name masked) | precision |
|---|---|---|
| brpii, before tuning | 66.1% | 95.6% |
| **brpii 0.1** | **74.7%** | **95.3%** |

Rules were tuned on LeNER-Br's dev and train sets only (85.8% / 98.9% and 80.7% / 98.8% there).
The test set was measured three times, after each tuning step, and its errors were never looked
at. Recall is strict: a name counts only if all of it is covered, since masking half a name
leaks the rest. Legal text is hard for names (all-caps headers, judges, authors cited); on
the dev set, the misses were mostly surnames the lexicon does not know.

**A second corpus, never tuned on.** Individual people in
[UlyssesNER-Br](https://github.com/Convenio-Camara-dos-Deputados/ulyssesner-br-propor) (bills
from the Chamber of Deputies, PROPOR 2022): 401 names in 150 documents, measured once, after
all tuning was done (`python benchmarks/ulysses.py --download`).

| | recall (whole name masked) | at least partly | precision |
|---|---|---|---|
| brpii 0.1 | 72.8% | 76.1% | 92.7% |

A different kind of text (bills, signatures, cited authorities) lands within two or three
points of the LeNER-Br test, which is the sign that the name rules were not fitted to one
corpus. It also confirms the limit: about one name in four is still not fully masked.

**Generated messages** (`python benchmarks/run.py`): 1,200 support messages, forms and chats
built from brmatch's synthetic people, with hard negatives (order and protocol numbers,
amounts, dates, product codes). brpii: recall 100.0%, precision 100.0%. The regular expressions
most systems use: recall 45.0%, precision 60.0% (720 false positives, mostly order numbers taken
for CPFs). Treat this one as a regression test, not as evidence: the same person wrote the
templates and the detector.

## Install

```bash
pip install "brpii[mcp]"   # or just: pip install brpii
```

## CLI

```bash
brpii scan ticket.txt                      # findings, values masked in the report
brpii scan ticket.txt --show-values --json # full values, machine-readable
brpii scan customers.csv                   # per column: how many cells hold what
brpii redact ticket.txt --style partial
brpii redact customers.csv --style pseudonym --key "$BRPII_KEY" -o shared.csv
```

`--kinds cpf,email` limits the kinds, `--min-confidence 0.8` raises the bar, `--lang pt-BR`
gives Portuguese messages and labels. CSV files keep their delimiter (`,` or `;`), and column
names count as context: a column called "CPF" or "Telefone" says what its numbers are.

## Python

```python
from brpii import redact, scan

for f in scan("Cliente: Joao Pedro Lima, CPF 529.982.247-25"):
    print(f.kind, f.text, f.confidence, f.reason)

print(redact("tel (11) 98765-4321", "pseudonym", key="team-secret").text)
```

`scan_table` and `redact_table` take a list of row dicts.

## For AI agents (MCP)

```bash
claude mcp add brpii -- brpii mcp
```

| Tool | What it does |
|---|---|
| `find_personal_data(text, kinds?, min_confidence?)` | findings with offsets, confidence and reason |
| `mask_personal_data(text, style, key?, lang?)` | the masked text |
| `find_personal_data_in_table(rows)` | per-column report |
| `mask_personal_data_in_table(rows, style, key?, lang?)` | the masked table |

Ask your agent: *"Before you summarize this spreadsheet, mask the personal data with
pseudonyms."*

## Limitations

- Names: about one in four names in hard text (legal documents) is not fully masked. Lowercase
  names ("maria silva") are not detected. Review before publishing anything sensitive.
- Addresses need a street type and a number. RG numbers (no national check digit) are not
  detected.
- `partial` and `label` cannot be reversed; `pseudonym` cannot either without the key, but keep
  the key secret: anyone with it can test whether a known value is in a file.
- It reduces risk; it does not make a dataset anonymous under LGPD on its own.

## Contributing

See [AGENTS.md](AGENTS.md) for setup, checks and conventions. It applies to humans too.

## License

MIT
