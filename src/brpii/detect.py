"""Find Brazilian personal data in text. Every finding says what it is, how sure the detector
is (0 to 1) and why: check digits, format, or a context word such as "CPF:" right before it.

Numbers are validated whenever the document has check digits (CPF, CNPJ, PIS, voter ID, SUS
card, credit card), so order numbers, protocols and amounts are not flagged by shape alone.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator, Sequence
from dataclasses import asdict, dataclass

from brmatch import normalize_phone, validate_cnpj, validate_cpf

from brpii.lexicon import (
    CONTEXT,
    FIRST_NAMES,
    GENERATIONAL,
    NAMED_AFTER,
    NOT_NAME_STARTERS,
    NOT_PERSONAL,
    PARTICLES,
    PLACE_PREFIXES,
    ROLE_WORDS,
    SURNAMES,
    fold,
)

KINDS = (
    "cpf",
    "cnpj",
    "email",
    "phone",
    "cep",
    "card",
    "pis",
    "voter_id",
    "cns",
    "plate",
    "name",
    "address",
    "birth_date",
)
CONTEXT_WINDOW = 32  # characters before a value searched for a context word
DEFAULT_MIN_CONFIDENCE = 0.5


@dataclass(frozen=True)
class Finding:
    kind: str
    start: int
    end: int
    text: str
    confidence: float
    reason: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def only_digits(text: str) -> str:
    return "".join(c for c in text if c.isdigit())


# A period ends a clause after a number or a full word, not after an abbreviation ("tel.", "Sr.").
BOUNDARY = re.compile(r"(?:(?<=\d)|(?<=[A-Za-zÀ-ÿ]{5}))\.\s|[;,]\s|[\n|]")


def _mentions(text: str, start: int, terms: Sequence[str]) -> bool:
    """A term in the words right before ``start``, within the same clause: a label does not
    reach past a period, semicolon, comma or line break ("CPF 1.... Pedido 2..." keeps them apart)."""
    before = text[max(0, start - CONTEXT_WINDOW) : start]
    cuts = [m.end() for m in BOUNDARY.finditer(before)]
    before = fold(before[cuts[-1] :] if cuts else before)
    return any(re.search(rf"(?<![a-z]){re.escape(term)}(?![a-z])", before) for term in terms)


def _has_context(text: str, start: int, kind: str) -> bool:
    return _mentions(text, start, CONTEXT[kind])


def _not_personal(text: str, start: int) -> bool:
    """A word such as 'pedido' or 'protocolo' right before the number."""
    return _mentions(text, start, NOT_PERSONAL)


# --- check digits ---------------------------------------------------------------------------


def pis_valid(digits: str) -> bool:
    if len(digits) != 11 or len(set(digits)) == 1:
        return False
    total = sum(int(d) * w for d, w in zip(digits[:10], (3, 2, 9, 8, 7, 6, 5, 4, 3, 2), strict=True))
    check = 11 - total % 11
    return int(digits[10]) == (0 if check >= 10 else check)


def voter_id_valid(digits: str) -> bool:
    """Título de eleitor: 8 sequential digits, 2 for the state (01 to 28), 2 check digits."""
    if len(digits) != 12 or not 1 <= int(digits[8:10]) <= 28:
        return False
    state = int(digits[8:10])

    def check(total: int) -> int:
        rest = total % 11
        if rest == 10:
            return 0
        return 1 if rest == 0 and state in (1, 2) else rest

    first = check(sum(int(digits[i]) * (i + 2) for i in range(8)))
    second = check(int(digits[8]) * 7 + int(digits[9]) * 8 + first * 9)
    return digits[10:] == f"{first}{second}"


def cns_valid(digits: str) -> bool:
    """Cartão Nacional de Saúde (SUS): 15 digits, weighted sum divisible by 11."""
    if len(digits) != 15 or digits[0] not in "12789":
        return False
    return sum(int(d) * (15 - i) for i, d in enumerate(digits)) % 11 == 0


def luhn_valid(digits: str) -> bool:
    total = 0
    for i, d in enumerate(reversed(digits)):
        n = int(d) * (2 if i % 2 else 1)
        total += n - 9 if n > 9 else n
    return total % 10 == 0


# --- detectors ------------------------------------------------------------------------------

NUMBER_11 = re.compile(
    r"(?<![\w.\-/])(?:\d{3}\.?\d{3}\.?\d{3}-?\d{2}|\d{3}\.\d{5}\.\d{2}-\d)(?![\w\-/]|[.,]\d)"
)
CPF_SHAPE = re.compile(r"\d{3}\.\d{3}\.\d{3}-\d{2}")
PIS_SHAPE = re.compile(r"\d{3}\.\d{5}\.\d{2}-\d")
CNPJ = re.compile(r"(?<![\w.\-/])[0-9A-Z]{2}\.?[0-9A-Z]{3}\.?[0-9A-Z]{3}/?[0-9A-Z]{4}-?\d{2}(?![\w\-/])")
EMAIL = re.compile(r"(?<![\w.+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}(?![\w-])")
PHONE = re.compile(
    r"(?<![\w+])(?:\+?55[\s.-]?)?(?:\(?\d{2}\)?[\s.-]?)?(?:9[\s.]?)?\d{4}[\s.-]?\d{4}(?![\w-])"
)
CEP = re.compile(r"(?<![\w.\-/])(?:\d{2}\.?\d{3}-\d{3}|\d{8})(?![\w\-/])")
CARD_GROUPED = re.compile(r"(?<![\w-])(?:\d{4}([ -])\d{4}\1\d{4}\1\d{4}|\d{4}([ -])\d{6}\2\d{5})(?![\w-])")
CARD_BARE = re.compile(r"(?<![\w.\-/])\d{13,19}(?![\w\-/])")
VOTER_ID = re.compile(r"(?<![\w.\-/])\d{4}\s?\d{4}\s?\d{4}(?![\w\-/])")
CNS = re.compile(r"(?<![\w.\-/])\d{3}\s?\d{4}\s?\d{4}\s?\d{4}(?![\w\-/])")
PLATE_MERCOSUL = re.compile(r"(?<![\w-])[A-Z]{3}\d[A-Z]\d{2}(?![\w-])")
PLATE_OLD = re.compile(r"(?<![\w-])[A-Z]{3}-?\d{4}(?![\w-])")
DATE = re.compile(r"(?<![\w/.-])\d{1,2}[/.-]\d{1,2}[/.-](?:\d{4}|\d{2})(?![\w/-]|\.\d)")
STREET_TYPES = (
    r"(?:Rua|R\.|Avenida|Av\.|Travessa|Tv\.|Alameda|Al\.|Estrada|Rodovia|Rod\.|Pra[çc]a|Largo|Viela)"
)
ADDRESS = re.compile(
    STREET_TYPES + r"\s+[^\n,;:()]{2,60}?(?:,\s*|\s+)(?:n[ºo°.]?\s*)?\d{1,5}[A-Za-z]?"
    r"(?:\s*[-,]\s*(?:apto?\.?|apartamento|casa|bloco|bl\.?|sala|cj\.?|conjunto)\s*[\w-]+)*",
)
WORD = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ'\u2019]*")


def _numbers_11(text: str) -> Iterator[Finding]:
    for m in NUMBER_11.finditer(text):
        raw, digits = m.group(), only_digits(m.group())
        cpf_ok = validate_cpf(digits).valid
        pis_ok = pis_valid(digits)
        found: Finding | None = None
        if pis_ok and _has_context(text, m.start(), "pis"):
            found = Finding(
                "pis", m.start(), m.end(), raw, 0.95, "PIS/NIS check digits match; preceded by 'PIS'"
            )
        elif cpf_ok:
            if CPF_SHAPE.fullmatch(raw) or _has_context(text, m.start(), "cpf"):
                found = Finding("cpf", m.start(), m.end(), raw, 0.97, "CPF check digits match")
            elif _has_context(text, m.start(), "phone"):
                found = Finding(
                    "cpf", m.start(), m.end(), raw, 0.55, "CPF check digits match, but labelled as a phone"
                )
            elif _not_personal(text, m.start()):
                found = Finding(
                    "cpf", m.start(), m.end(), raw, 0.4, "CPF check digits match, but labelled as a code"
                )
            else:
                found = Finding("cpf", m.start(), m.end(), raw, 0.85, "CPF check digits match (bare number)")
        elif pis_ok and PIS_SHAPE.fullmatch(raw):
            found = Finding("pis", m.start(), m.end(), raw, 0.9, "PIS/NIS format and check digits")
        elif _has_context(text, m.start(), "cpf"):
            found = Finding(
                "cpf", m.start(), m.end(), raw, 0.6, "labelled CPF, but check digits do not match (mistyped?)"
            )
        if found:
            yield found


def _cnpjs(text: str) -> Iterator[Finding]:
    for m in CNPJ.finditer(text):
        raw = m.group()
        if not validate_cnpj(raw).valid:
            if _has_context(text, m.start(), "cnpj") and any(c in raw for c in "./"):
                yield Finding(
                    "cnpj", m.start(), m.end(), raw, 0.6, "labelled CNPJ, but check digits do not match"
                )
            continue
        formatted = "/" in raw
        if formatted or _has_context(text, m.start(), "cnpj"):
            yield Finding("cnpj", m.start(), m.end(), raw, 0.97, "CNPJ check digits match")
        elif raw.isdigit() and not _not_personal(text, m.start()):
            yield Finding("cnpj", m.start(), m.end(), raw, 0.85, "CNPJ check digits match (bare number)")
        else:
            yield Finding(
                "cnpj", m.start(), m.end(), raw, 0.55, "alphanumeric CNPJ check digits match (bare code)"
            )


def _emails(text: str) -> Iterator[Finding]:
    for m in EMAIL.finditer(text):
        yield Finding("email", m.start(), m.end(), m.group(), 0.99, "e-mail address")


def _phones(text: str) -> Iterator[Finding]:
    for m in PHONE.finditer(text):
        raw = m.group().strip()
        start = m.start() + (len(m.group()) - len(m.group().lstrip()))
        context = _has_context(text, start, "phone")
        if not context and _not_personal(text, start):
            continue
        if normalize_phone(raw):
            formatted = any(c in raw for c in "()+- .")
            confidence = 0.95 if context else 0.9 if formatted else 0.7
            yield Finding(
                "phone", start, start + len(raw), raw, confidence, "Brazilian phone number with area code"
            )
        elif context and len(only_digits(raw)) in (8, 9):
            yield Finding(
                "phone", start, start + len(raw), raw, 0.75, "labelled phone number without area code"
            )


def _ceps(text: str) -> Iterator[Finding]:
    for m in CEP.finditer(text):
        raw, context = m.group(), _has_context(text, m.start(), "cep")
        if "-" in raw:
            yield Finding("cep", m.start(), m.end(), raw, 0.95 if context else 0.85, "CEP format 00000-000")
        elif context:
            yield Finding("cep", m.start(), m.end(), raw, 0.9, "8 digits labelled CEP")


def _cards(text: str) -> Iterator[Finding]:
    for m in CARD_GROUPED.finditer(text):
        digits = only_digits(m.group())
        if luhn_valid(digits) and digits[0] in "3456":
            yield Finding(
                "card", m.start(), m.end(), m.group(), 0.95, "payment card number (Luhn check passes)"
            )
    for m in CARD_BARE.finditer(text):
        digits = m.group()
        if luhn_valid(digits) and digits[0] in "3456" and _has_context(text, m.start(), "card"):
            yield Finding("card", m.start(), m.end(), digits, 0.9, "labelled card number (Luhn check passes)")


def _voter_ids(text: str) -> Iterator[Finding]:
    for m in VOTER_ID.finditer(text):
        if voter_id_valid(only_digits(m.group())):
            context = _has_context(text, m.start(), "voter_id")
            if not context and _not_personal(text, m.start()):
                continue
            yield Finding(
                "voter_id",
                m.start(),
                m.end(),
                m.group(),
                0.95 if context else 0.7,
                "voter ID (título) check digits",
            )


def _cns(text: str) -> Iterator[Finding]:
    for m in CNS.finditer(text):
        digits = only_digits(m.group())
        if not cns_valid(digits):
            continue
        context = _has_context(text, m.start(), "cns")
        if not context and _not_personal(text, m.start()):
            continue
        spaced = " " in m.group()
        confidence = 0.95 if context else 0.85 if spaced else 0.6
        yield Finding("cns", m.start(), m.end(), m.group(), confidence, "SUS card (CNS) check digits")


def _plates(text: str) -> Iterator[Finding]:
    for m in PLATE_MERCOSUL.finditer(text):
        context = _has_context(text, m.start(), "plate")
        if not context and _not_personal(text, m.start()):
            continue
        yield Finding(
            "plate", m.start(), m.end(), m.group(), 0.95 if context else 0.75, "Mercosul vehicle plate"
        )
    for m in PLATE_OLD.finditer(text):
        context = _has_context(text, m.start(), "plate")
        if context or "-" in m.group():
            yield Finding("plate", m.start(), m.end(), m.group(), 0.95 if context else 0.65, "vehicle plate")


def _birth_dates(text: str) -> Iterator[Finding]:
    for m in DATE.finditer(text):
        if _has_context(text, m.start(), "birth_date"):
            yield Finding("birth_date", m.start(), m.end(), m.group(), 0.9, "date labelled as birth date")


def _addresses(text: str) -> Iterator[Finding]:
    for m in ADDRESS.finditer(text):
        yield Finding("address", m.start(), m.end(), m.group(), 0.9, "street, name and number")


def _is_name_word(word: str, upper_mode: bool) -> bool:
    """A word that can continue a name: capitalized like the name, and not a title or role."""
    folded = fold(word)
    if folded in ROLE_WORDS or folded in NOT_NAME_STARTERS:
        return False
    if folded in PLACE_PREFIXES and folded not in SURNAMES:
        return False  # "Júri São Paulo" stops at "São"; "Maria dos Santos" goes on
    if upper_mode:
        return word.isupper() and len(word) >= 2
    return word[0].isupper() and not (word.isupper() and len(word) > 1)


def _name_start(text: str, words: Sequence[re.Match[str]], i: int) -> str | None:
    """How a name could start at ``words[i]``: "first" (a known first name) or "surname" (an
    unknown capitalized word, accepted later only if a known surname follows). None for places
    ("São Paulo"), sentence starters and businesses."""
    first = words[i].group()
    folded = fold(first)
    if not first[0].isupper() or folded in PARTICLES:
        return None
    if i > 0:
        previous = words[i - 1]
        joined = text[previous.end() : words[i].start()] == " "
        if joined and fold(previous.group()) in PLACE_PREFIXES | NAMED_AFTER:
            return None
    if folded in FIRST_NAMES:
        return "first"
    if folded in NOT_NAME_STARTERS or folded in ROLE_WORDS or folded in PLACE_PREFIXES | NAMED_AFTER:
        return None
    if folded in SURNAMES or len(first) < 3:
        return None
    return "surname"


def _name_parts(text: str, words: Sequence[re.Match[str]], i: int) -> list[re.Match[str]]:
    """The words of the name starting at ``words[i]``: names and joining particles."""
    upper_mode = words[i].group().isupper() and len(words[i].group()) > 1
    parts = [words[i]]
    for j in range(i + 1, min(len(words), i + 7)):
        if text[parts[-1].end() : words[j].start()] not in (" ", "\u00a0"):
            break
        word = words[j].group()
        if fold(word) in PARTICLES and (word.islower() or word.isupper()):
            following = words[j + 1].group() if j + 1 < len(words) else ""
            if fold(word) == "e" and fold(following) not in SURNAMES:
                break  # "e" joins surnames ("Souza e Silva"), not places or other names
        elif not _is_name_word(word, upper_mode):
            break
        parts.append(words[j])
    while parts and fold(parts[-1].group()) in PARTICLES:
        parts.pop()
    return parts


def _names(text: str) -> Iterator[Finding]:
    words = list(WORD.finditer(text))
    i = 0
    while i < len(words):
        mode = _name_start(text, words, i)
        parts = _name_parts(text, words, i) if mode else []
        names = [p.group() for p in parts if fold(p.group()) not in PARTICLES]
        known = sum(fold(n) in SURNAMES or fold(n) in GENERATIONAL for n in names[1:])
        middle = sum(fold(n) in FIRST_NAMES for n in names[1:])
        if len(names) < 2 or (mode == "surname" and not known and not middle):
            i += 1
            continue
        start, end = parts[0].start(), parts[-1].end()
        if mode == "surname":
            context = _has_context(text, start, "name")
            confidence = 0.85 if context else 0.75
            reason = "capitalized words with a known surname or middle name"
        elif known:
            confidence, reason = 0.9, "known first name followed by known surname"
        elif _has_context(text, start, "name"):
            confidence, reason = 0.85, "known first name, introduced as a name"
        else:
            confidence, reason = 0.7, "known first name followed by capitalized words"
        yield Finding("name", start, end, text[start:end], confidence, reason)
        i = words.index(parts[-1]) + 1


DETECTORS: dict[str, Callable[[str], Iterator[Finding]]] = {
    "cpf": _numbers_11,  # also yields PIS
    "cnpj": _cnpjs,
    "email": _emails,
    "phone": _phones,
    "cep": _ceps,
    "card": _cards,
    "voter_id": _voter_ids,
    "cns": _cns,
    "plate": _plates,
    "name": _names,
    "address": _addresses,
    "birth_date": _birth_dates,
}


def scan(
    text: str, kinds: Sequence[str] | None = None, min_confidence: float = DEFAULT_MIN_CONFIDENCE
) -> list[Finding]:
    """Every piece of personal data in ``text``, in reading order, without overlaps.

    Overlapping candidates are resolved by confidence, then by length: "Rua Maria Antônia, 294"
    is one address, not a name inside an address.
    """
    wanted = set(kinds or KINDS)
    unknown = wanted - set(KINDS)
    if unknown:
        raise ValueError(f"unknown kinds: {', '.join(sorted(unknown))}; choose from {', '.join(KINDS)}")
    candidates = [
        f
        for detector in dict.fromkeys(DETECTORS.values())
        for f in detector(text)
        if f.kind in wanted and f.confidence >= min_confidence
    ]
    candidates.sort(key=lambda f: (-f.confidence, -(f.end - f.start), f.start))
    kept: list[Finding] = []
    for finding in candidates:
        if all(finding.end <= k.start or finding.start >= k.end for k in kept):
            kept.append(finding)
    return sorted(kept, key=lambda f: f.start)
