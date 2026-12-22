"""Mask the personal data that ``scan`` finds, in one of three styles.

- ``label``: replace each value with its kind, e.g. ``[CPF]``.
- ``partial``: keep what is usually shown in Brazil, e.g. ``***.456.789-**`` for a CPF (the
  gov.br style), the area code and last digits of a phone, the domain of an e-mail.
- ``pseudonym``: replace each value with a fake of the same kind and format, derived from a
  secret key with HMAC. The same value always gets the same fake under the same key, so joins
  across files still work, and fake documents have valid check digits.
"""

from __future__ import annotations

import hashlib
import hmac
import random
import re
import secrets
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from brmatch.documents import cnpj_check_digits, cpf_check_digits

from brpii.detect import DEFAULT_MIN_CONFIDENCE, Finding, cns_valid, luhn_valid, only_digits, scan
from brpii.lexicon import FIRST_NAMES, PARTICLES, SURNAMES, fold

STYLES = ("label", "partial", "pseudonym")
LABELS = {
    "en": {
        "cpf": "CPF",
        "cnpj": "CNPJ",
        "email": "EMAIL",
        "phone": "PHONE",
        "cep": "CEP",
        "card": "CARD",
        "pis": "PIS",
        "voter_id": "VOTER_ID",
        "cns": "CNS",
        "plate": "PLATE",
        "name": "NAME",
        "address": "ADDRESS",
        "birth_date": "BIRTH_DATE",
    },
    "pt-BR": {
        "cpf": "CPF",
        "cnpj": "CNPJ",
        "email": "EMAIL",
        "phone": "TELEFONE",
        "cep": "CEP",
        "card": "CARTAO",
        "pis": "PIS",
        "voter_id": "TITULO_ELEITOR",
        "cns": "CNS",
        "plate": "PLACA",
        "name": "NOME",
        "address": "ENDERECO",
        "birth_date": "DATA_NASCIMENTO",
    },
}
FAKE_FIRST = tuple(sorted(FIRST_NAMES))
FAKE_LAST = tuple(sorted(SURNAMES))
FAKE_STREETS = ("das Acácias", "dos Ipês", "Sete de Setembro", "XV de Novembro", "das Palmeiras", "do Sol")


@dataclass
class Redaction:
    text: str
    findings: list[Finding] = field(default_factory=list)


def _fill_digits(raw: str, digits: str) -> str:
    """Put ``digits`` into the digit positions of ``raw``, keeping its punctuation."""
    it = iter(digits)
    return "".join(next(it) if c.isdigit() else c for c in raw)


def _random_digits(rng: random.Random, n: int) -> str:
    return "".join(str(rng.randrange(10)) for _ in range(n))


def _case_like(word: str, model: str) -> str:
    if model.isupper() and len(model) > 1:
        return word.upper()
    return word.capitalize()


def _fake_cpf(raw: str, rng: random.Random) -> str:
    base = _random_digits(rng, 9)
    return _fill_digits(raw, base + cpf_check_digits(base))


def _fake_cnpj(raw: str, rng: random.Random) -> str:
    base = _random_digits(rng, 12)
    return _fill_digits(re.sub(r"[A-Z]", "0", raw), base + cnpj_check_digits(base))


def _fake_email(raw: str, rng: random.Random) -> str:
    return f"{rng.choice(FAKE_FIRST)}.{rng.choice(FAKE_LAST)}{rng.randrange(100)}@example.com"


def _fake_phone(raw: str, rng: random.Random) -> str:
    """Keep the country and area codes (region, not person); replace the number."""
    digits = only_digits(raw)
    keep = 4 if digits.startswith("55") and len(digits) >= 12 else 2 if len(digits) >= 10 else 0
    mobile = len(digits) - keep == 9
    tail = ("9" if mobile else "") + _random_digits(rng, len(digits) - keep - (1 if mobile else 0))
    return _fill_digits(raw, digits[:keep] + tail)


def _valid_fake(raw: str, rng: random.Random, first: str, valid: Callable[[str], bool]) -> str:
    length = len(only_digits(raw))
    while True:
        candidate = first + _random_digits(rng, length - 1)
        if valid(candidate):
            return _fill_digits(raw, candidate)


def _fake_card(raw: str, rng: random.Random) -> str:
    return _valid_fake(raw, rng, only_digits(raw)[0], luhn_valid)


def _fake_cns(raw: str, rng: random.Random) -> str:
    return _valid_fake(raw, rng, "7", cns_valid)  # 7: a provisional card number


def _fake_plate(raw: str, rng: random.Random) -> str:
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    return "".join(
        rng.choice(letters) if c.isalpha() else str(rng.randrange(10)) if c.isdigit() else c for c in raw
    )


def _fake_name(raw: str, rng: random.Random) -> str:
    out = []
    for i, word in enumerate(raw.split(" ")):
        if fold(word) in PARTICLES:
            out.append(word)
        else:
            out.append(_case_like(rng.choice(FAKE_FIRST if i == 0 else FAKE_LAST), word))
    return " ".join(out)


def _fake_address(raw: str, rng: random.Random) -> str:
    street = raw.split(" ", 1)[0]
    return f"{street} {rng.choice(FAKE_STREETS)}, {rng.randrange(10, 2000)}"


def _fake_birth_date(raw: str, rng: random.Random) -> str:
    day, month, year = rng.randrange(1, 29), rng.randrange(1, 13), rng.randrange(1940, 2006)
    separator = next((c for c in raw if not c.isdigit()), "/")
    year_text = str(year) if len(raw.rsplit(separator, maxsplit=1)[-1]) == 4 else f"{year % 100:02d}"
    return f"{day:02d}{separator}{month:02d}{separator}{year_text}"


def _fake_digits(raw: str, rng: random.Random) -> str:
    return _fill_digits(raw, _random_digits(rng, len(only_digits(raw))))


FAKERS: dict[str, Callable[[str, random.Random], str]] = {
    "cpf": _fake_cpf,
    "cnpj": _fake_cnpj,
    "email": _fake_email,
    "phone": _fake_phone,
    "card": _fake_card,
    "cns": _fake_cns,
    "plate": _fake_plate,
    "name": _fake_name,
    "address": _fake_address,
    "birth_date": _fake_birth_date,
}


def _fake(finding: Finding, rng: random.Random) -> str:
    """A fake of the same kind and format (cep, pis and voter_id keep only the shape)."""
    return FAKERS.get(finding.kind, _fake_digits)(finding.text, rng)


def _partial(finding: Finding, label: str) -> str:
    raw, kind = finding.text, finding.kind
    digits = only_digits(raw)
    if kind == "cpf" and len(digits) == 11:
        keep = {3, 4, 5, 6, 7, 8}  # the gov.br style: ***.456.789-**
        seen = -1
        out = []
        for c in raw:
            if c.isdigit():
                seen += 1
                out.append(c if seen in keep else "*")
            else:
                out.append(c)
        return "".join(out)
    if kind == "email":
        user, _, domain = raw.partition("@")
        return f"{user[:1]}***@{domain}"
    if kind in ("phone", "card"):
        total = len(digits)
        keep_head = 2 if kind == "phone" and total >= 10 and not digits.startswith("55") else 0
        if kind == "phone" and digits.startswith("55") and total >= 12:
            keep_head = 4
        seen = -1
        out = []
        for c in raw:
            if c.isdigit():
                seen += 1
                out.append(c if seen < keep_head or seen >= total - 4 else "*")
            else:
                out.append(c)
        return "".join(out)
    return f"[{label}]"


def mask_value(finding: Finding, style: str, labels: dict[str, str], secret: bytes) -> str:
    """The replacement for one finding in the given style."""
    if style == "label":
        return f"[{labels[finding.kind]}]"
    if style == "partial":
        return _partial(finding, labels[finding.kind])
    normalized = only_digits(finding.text) or fold(finding.text)
    digest = hmac.new(secret, f"{finding.kind}:{normalized}".encode(), hashlib.sha256).digest()
    return _fake(finding, random.Random(int.from_bytes(digest[:8], "big")))


def redact(
    text: str,
    style: str = "label",
    *,
    kinds: Sequence[str] | None = None,
    min_confidence: float = DEFAULT_MIN_CONFIDENCE,
    key: str | None = None,
    lang: str = "en",
    ner: bool = False,
) -> Redaction:
    """Mask every finding in ``text``. ``key`` makes pseudonyms repeatable across calls; without
    it a random key is used, so the same value still gets the same fake within this text.
    ``ner=True`` adds the optional name model, as in ``scan``."""
    if style not in STYLES:
        raise ValueError(f"unknown style {style!r}; choose from {', '.join(STYLES)}")
    labels = LABELS.get(lang, LABELS["en"])
    secret = (key or secrets.token_hex(16)).encode()
    findings = scan(text, kinds, min_confidence, ner=ner)
    pieces = []
    last = 0
    for f in findings:
        pieces.append(text[last : f.start])
        pieces.append(mask_value(f, style, labels, secret))
        last = f.end
    pieces.append(text[last:])
    return Redaction("".join(pieces), findings)
