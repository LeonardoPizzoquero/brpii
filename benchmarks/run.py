"""Benchmark: recall and precision on generated Brazilian messages with known personal data.

    python benchmarks/run.py

The people come from brmatch's synthetic generator (no real data). Messages mix customer
support, forms and chat, with personal data in several formats, and hard negatives: order and
protocol numbers, amounts, dates, product codes. Half of the names use first names that are
NOT in brpii's lexicon, to measure the lexicon's blind spot honestly.

Recall is strict: a value counts as found only if the findings cover all of it, since masking
half a name leaks the rest.

Baseline: the regular expressions most systems use (CPF, e-mail, phone, CEP, card shapes),
without check digits, context or names.
"""

from __future__ import annotations

import argparse
import random
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from brmatch import GeneratorConfig, generate_people
from brmatch.documents import cnpj_check_digits

from brpii.detect import scan
from brpii.lexicon import FIRST_NAMES, fold

UNKNOWN_FIRST_NAMES = (
    "Kauã", "Josineide", "Creuza", "Kethlen", "Railson", "Lucivânia", "Uirá", "Tauane",
    "Iranildo", "Jucinei", "Kauane", "Dorivaldina", "Cleidimar", "Ivonildes",
)  # fmt: skip
assert not {fold(n) for n in UNKNOWN_FIRST_NAMES} & FIRST_NAMES, "unknown names must be outside the lexicon"

TEMPLATES = (
    "Olá, meu nome é {name} e meu CPF é {cpf}. Pedido {order} não chegou.",
    "Cadastro: {name}, nascido em {birth}, telefone {phone}, e-mail {email}.",
    "Prezados, segue o protocolo {protocol}. Favor retornar para {email} ou no {phone}.",
    "NOME: {name_upper} | CPF: {cpf_bare} | CEP: {cep}",
    "Entregar na {address}, CEP {cep}. Valor R$ {amount}, vencimento {date}.",
    "oi, aqui é {name}, meu whats é {phone_bare}. paguei com o cartão {card}",
    "Veículo placa {plate} registrado em {date}. SKU {product} em estoque.",
    "A empresa {cnpj} emitiu a nota {order} em {date} no valor de R$ {amount}.",
    "Por favor atualize o endereço de {name} para {address}.",
    "Lote {lote} produzido em {date}; código {product}; código interno {code11}.",
)
PERSONAL = {
    "name": "name",
    "name_upper": "name",
    "cpf": "cpf",
    "cpf_bare": "cpf",
    "birth": "birth_date",
    "phone": "phone",
    "phone_bare": "phone",
    "email": "email",
    "cep": "cep",
    "address": "address",
    "card": "card",
    "plate": "plate",
    "cnpj": "cnpj",
}


def luhn_card(rng: random.Random) -> str:
    while True:
        digits = "4" + "".join(str(rng.randrange(10)) for _ in range(15))
        total = 0
        for i, d in enumerate(reversed(digits)):
            n = int(d) * (2 if i % 2 else 1)
            total += n - 9 if n > 9 else n
        if total % 10 == 0:
            return " ".join(digits[i : i + 4] for i in range(0, 16, 4))


def cnpj(rng: random.Random) -> str:
    base = "".join(str(rng.randrange(10)) for _ in range(8)) + "0001"
    d = base + cnpj_check_digits(base)
    return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}"


def values(person: dict[str, str], rng: random.Random, unknown_name: bool) -> dict[str, str]:
    name = person["name"]
    if unknown_name:
        name = rng.choice(UNKNOWN_FIRST_NAMES) + " " + name.split(" ", 1)[1]
    phone_digits = "".join(c for c in person["phone"] if c.isdigit())
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    return {
        "name": name,
        "name_upper": name.upper(),
        "cpf": person["cpf"],
        "cpf_bare": "".join(c for c in person["cpf"] if c.isdigit()),
        "birth": person["birth_date"],
        "phone": person["phone"],
        "phone_bare": phone_digits,
        "email": person["email"],
        "cep": person["cep"],
        "address": f"{person['street']}, {person['number']}",
        "card": luhn_card(rng),
        "plate": "".join(rng.choice(letters) for _ in range(3))
        + str(rng.randrange(10))
        + rng.choice(letters)
        + f"{rng.randrange(100):02d}",
        "cnpj": cnpj(rng),
        # hard negatives
        "order": "".join(str(rng.randrange(10)) for _ in range(11)),
        "protocol": "".join(str(rng.randrange(10)) for _ in range(15)),
        "amount": f"{rng.randrange(1, 9)}.{rng.randrange(1000):03d},{rng.randrange(100):02d}",
        "date": f"{rng.randrange(1, 29):02d}/{rng.randrange(1, 13):02d}/2026",
        "product": "".join(rng.choice(letters) for _ in range(3))
        + str(rng.randrange(10))
        + rng.choice(letters)
        + f"{rng.randrange(100):02d}",
        "lote": "".join(str(rng.randrange(10)) for _ in range(8)),
        "code11": "".join(str(rng.randrange(10)) for _ in range(11)),
    }


def build(template: str, vals: dict[str, str]) -> tuple[str, list[tuple[str, int, int, bool]]]:
    """The message and its gold spans: (kind, start, end, unknown name?)."""
    text, gold, last = "", [], 0
    for m in re.finditer(r"\{(\w+)\}", template):
        text += template[last : m.start()]
        value = vals[m.group(1)]
        if m.group(1) in PERSONAL:
            gold.append(
                (PERSONAL[m.group(1)], len(text), len(text) + len(value), m.group(1).startswith("name"))
            )
        text += value
        last = m.end()
    return text + template[last:], gold


BASELINE = {
    "cpf": re.compile(r"\d{3}\.?\d{3}\.?\d{3}-?\d{2}"),
    "email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
    "phone": re.compile(r"\(?\d{2}\)?\s?9?\d{4}-?\d{4}"),
    "cep": re.compile(r"\d{5}-?\d{3}"),
    "card": re.compile(r"(?:\d{4}[ -]?){3}\d{4}"),
}


def baseline_scan(text: str) -> list[tuple[str, int, int]]:
    found: list[tuple[str, int, int]] = []
    for kind, pattern in BASELINE.items():
        for m in pattern.finditer(text):
            if all(m.end() <= s or m.start() >= e for _, s, e in found):
                found.append((kind, m.start(), m.end()))
    return found


def covered(text: str, span: tuple[int, int], found: list[tuple[int, int]]) -> bool:
    """Every non-space character of the gold span is inside some finding of the same kind:
    masking it would hide the whole value, not just part of it."""
    return all(text[i].isspace() or any(s <= i < e for s, e in found) for i in range(span[0], span[1]))


def overlaps(a: tuple[int, int], b: tuple[int, int]) -> bool:
    return a[0] < b[1] and b[0] < a[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ner", action="store_true", help="also use the optional name model")
    ner = parser.parse_args().ner
    rng = random.Random(2026)
    people = generate_people(GeneratorConfig(entities=1200, duplicate_rate=0, seed=7))
    hits: dict[str, Counter[str]] = {"brpii": Counter(), "baseline": Counter()}
    gold_counts: Counter[str] = Counter()
    found_counts = {"brpii": Counter(), "baseline": Counter()}
    correct = {"brpii": Counter(), "baseline": Counter()}
    messages = 0
    for i, person in enumerate(people):
        template = TEMPLATES[i % len(TEMPLATES)]
        text, gold = build(template, values(person, rng, unknown_name=i % 2 == 1))
        messages += 1
        systems = {
            "brpii": [(f.kind, f.start, f.end) for f in scan(text, ner=ner)],
            "baseline": baseline_scan(text),
        }
        for kind, start, end, is_name in gold:
            key = ("name (unknown first name)" if i % 2 else "name (known first name)") if is_name else kind
            gold_counts[key] += 1
            for system, found in systems.items():
                if covered(text, (start, end), [(s, e) for k, s, e in found if k == kind]):
                    hits[system][key] += 1
        for system, found in systems.items():
            for k, s, e in found:
                found_counts[system][k] += 1
                if any(k == g[0] and overlaps((s, e), (g[1], g[2])) for g in gold):
                    correct[system][k] += 1

    def pct(a: int, b: int) -> str:
        return f"{100 * a / b:.1f}%" if b else "n/a"

    print(f"{messages} generated messages, {sum(gold_counts.values())} pieces of personal data.\n")
    print(
        "| kind | items | recall, baseline regex | recall, brpii | precision, baseline | precision, brpii |"
    )
    print("|---|---|---|---|---|---|")
    for key in sorted(gold_counts):
        kind = "name" if key.startswith("name") else key
        precision = {
            s: pct(correct[s][kind], found_counts[s][kind]) if not key.startswith("name (unknown") else ""
            for s in hits
        }
        print(
            f"| {key} | {gold_counts[key]} | {pct(hits['baseline'][key], gold_counts[key])} "
            f"| {pct(hits['brpii'][key], gold_counts[key])} "
            f"| {precision['baseline']} | {precision['brpii']} |"
        )
    total = sum(gold_counts.values())
    for system in ("baseline", "brpii"):
        found = sum(found_counts[system].values())
        right = sum(correct[system].values())
        print(
            f"\n{system}: recall {pct(sum(hits[system].values()), total)}, precision {pct(right, found)}"
            f" ({found - right} false positives)",
            end="",
        )
    print()


if __name__ == "__main__":
    main()
