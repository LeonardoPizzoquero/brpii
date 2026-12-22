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

**Real documents, annotated by researchers.** Person names, the hardest detector:

| corpus | names | | whole name masked | precision |
|---|---|---|---|---|
| [LeNER-Br](https://github.com/peluz/lener-br) test (court documents, University of Brasília) | 233 | brpii 0.1 | 74.7% | 95.3% |
| | | **brpii 0.2** | **87.1%** | **98.1%** |
| [UlyssesNER-Br](https://github.com/Convenio-Camara-dos-Deputados/ulyssesner-br-propor) (bills, Chamber of Deputies) | 401 | brpii 0.1 | 72.8% | 92.7% |
| | | **brpii 0.2** | **92.8%** | **92.5%** |

How these numbers were kept honest:

- A name counts only if all of it is covered, since masking half a name leaks the rest.
- Rules were tuned on LeNER-Br's dev and train sets only. Its test set was measured three times
  for 0.1, once to accept the evolved candidate and once for 0.2. Nobody looked at its errors.
- UlyssesNER-Br was never used for tuning: once for 0.1 and once for 0.2, after the code was frozen.
- The 0.2 rules were found by an AI agent ([evolab](https://github.com/LeonardoPizzoquero/evolab),
  60 generations) and rewritten by hand to about a quarter of the size. The agent never saw the test
  documents, but both corpora are public, so a language model may have met them in training.
- *Correction*: the 0.1 README said 466 names in 11 documents for LeNER-Br. The download includes a
  file that repeats the whole set, so every name was counted twice: it is 233 names in 10
  documents. The percentages of 0.1 are the same either way.

Reproduce with `python benchmarks/lener.py --download` and `python benchmarks/ulysses.py --download`.

### With a neural model

A trained NER model reads the sentence instead of looking names up. We measured five, alone and
together with the rules. One of them, bertimbau-base-lener_br, was added after a first look at the
development documents. The model to combine and the rule to accept it were written down before
the two test sets were run, once:

| names found | training data | LeNER-Br: whole name / precision | UlyssesNER-Br: whole name / precision |
|---|---|---|---|
| brpii 0.2 (rules) | | 87.1% / 98.1% | 92.8% / 92.5% |
| [anonimato-ner-ptbr](https://huggingface.co/inples-tech/anonimato-ner-ptbr) (110 MB) | LeNER-Br, synthetic documents | 97.4% / 96.7% | 95.3% / 97.3% |
| [bertimbau-base-lener_br](https://huggingface.co/Luciano/bertimbau-base-lener_br) | LeNER-Br | 97.9% / 96.7% | 95.3% / 96.8% |
| [NER_harem_bert-base](https://huggingface.co/liaad/NER_harem_bert-base-portuguese-cased) | HAREM (general text) | 99.1% / 70.7% | 96.3% / 61.9% |
| [OpenMed-PII-Portuguese](https://huggingface.co/OpenMed/OpenMed-PII-Portuguese-SnowflakeMed-Large-568M-v1) (2.3 GB) | synthetic personal data | 49.8% / 96.6% | 72.1% / 97.8% |
| [distilbert-multilingual-ner-hrl](https://huggingface.co/Davlan/distilbert-base-multilingual-cased-ner-hrl) | news, 10 languages | 69.1% / 84.2% | 58.1% / 71.0% |
| **brpii 0.3 with `--ner`** (rules + anonimato) | | **97.4% / 96.3%** | **97.3% / 91.3%** |

- **A model alone beats the rules on names**, in recall and, on the bills, in precision too. The
  union masks the most among the precise options, which is what matters when a missed name is a leak.
  On UlyssesNER-Br it gains 4.5 points over the rules (95% interval 2.0 to 7.6).
- LeNER-Br flatters the two models trained on its other documents. UlyssesNER-Br is the fairer test.
- Both corpora are formal text. On chats and spreadsheets we have no real annotated data.
- The rules read about 136,000 words per second and the model about 2,000 (6-core desktop CPU), so
  it is optional. It only looks for names: documents keep their check digits.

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

To also use the name model (larger packages, plus 110 MB downloaded once):

```bash
pip install "brpii[ner]"
brpii ner-download
brpii redact ticket.txt --ner
```

The model runs on your computer: only `ner-download` touches the network, and text is never sent
anywhere. It is kept in `~/.cache/brpii` or in `$BRPII_MODEL_DIR`.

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

`scan_table` and `redact_table` take a list of row dicts. All four accept `ner=True`.

## For AI agents (MCP)

```bash
claude mcp add brpii -- brpii mcp        # or: brpii mcp --ner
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

- Names: in hard text, 7% to 13% of names are not fully masked, about 3% with `--ner` (see
  the results). Lowercase
  names ("maria silva") are not detected. Review before publishing anything sensitive.
- Addresses need a street type and a number. RG numbers (no national check digit) are not
  detected.
- `partial` and `label` cannot be reversed; `pseudonym` cannot either without the key, but keep
  the key secret: anyone with it can test whether a known value is in a file.
- It reduces risk; it does not make a dataset anonymous under LGPD on its own.

## Contributing

See [AGENTS.md](AGENTS.md) for setup, checks and conventions. It applies to humans too.

## License

MIT. The optional name model is downloaded from its authors' page and has its own license
(Apache-2.0; built on BERTimbau and LeNER-Br, both MIT).
