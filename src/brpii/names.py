"""Person names in Portuguese text.

A name is a run of capitalized words that starts with a known first name, holds a known surname,
or stands right after a title ("Dr.", "Ministro") or a label for people ("Apelante:"). Most of
the work is deciding where a run ends and which runs are something else: towns, streets and laws
named after people, companies, sentence openers.

The rules were found by ``evolab evolve`` on LeNER-Br (see ``evolab/lener-names/README.md``) and
reduced here to the ones that pay for themselves. Every finding says which rule accepted it.
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from functools import cache

from brpii.lexicon import (
    ALONE_NOT_FAMILY,
    ALONE_NOT_GIVEN,
    ARTICLES,
    CONTEXT,
    FIRST_NAMES,
    FOREIGN_PARTICLES,
    GENERATIONAL,
    LOCATIVES,
    NOT_NAMES,
    OPENERS,
    PARTICLES,
    PARTY_LABELS,
    PARTY_NOT_PEOPLE,
    PERSON_LABELS,
    PERSON_TITLES,
    PLACE_PREFIXES,
    PLACES_AND_THINGS,
    SPELLING_NOT_NAMES,
    SURNAMES,
    SURNAMES_ALSO_WORDS,
    THING_ADJECTIVES,
    THINGS,
    TITLE_MODIFIERS,
    TOWN_NOUNS,
    TOWNS_LIKE_PEOPLE,
    TOWNS_LIKE_TITLES,
    WORDS_ALSO_SURNAMES,
    fold,
)

WORD = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ'’]*")
KNOWN_NAMES = FIRST_NAMES | SURNAMES
ONLY_FIRST = FIRST_NAMES - SURNAMES
INNER_PARTICLES = PARTICLES - {"e"}  # "e" can also join two people
ANY_PARTICLES = PARTICLES | FOREIGN_PARTICLES
TITLES_AND_ADJECTIVES = PERSON_TITLES | THING_ADJECTIVES
KEEPS_NAME = WORDS_ALSO_SURNAMES | SURNAMES_ALSO_WORDS
NOT_AFTER_TITLE = PARTICLES | ARTICLES | NOT_NAMES
BEFORE_ALONE = OPENERS | ARTICLES | PERSON_TITLES
NOT_FAMILY = FIRST_NAMES | ALONE_NOT_FAMILY | GENERATIONAL | KEEPS_NAME
MAX_WORDS = 9
SPACES = (" ", "\u00a0")
INITIAL_GAP = re.compile(r" ?\. ?")
APOSTROPHE_GAP = re.compile(r" ?['’´`] ?")
TITLE_GAP = re.compile(r"[ \u00a0\t|.:()\-–—/ºª°]*")
SUFFIXES_OF_WORDS = (
    "cao", "sao", "coes", "soes", "mento", "mentos", "dade", "dades", "ncia", "ncias", "ismo", "ismos",
    "agem", "agens", "avel", "aveis", "ivel", "iveis", "orio", "orios", "oria", "orias", "tivo", "tiva",
    "tivos", "tivas",
)  # fmt: skip
COMPANY_AFTER = re.compile(
    r"\s*(?:[-–]\s*)?(?:S\s*/\s*A\b|S\s*\.\s*A\b|SA\b|LTDA|Ltda|EIRELI|Eireli|EPP\b|ME\b|CIA\b|Cia\b|&)"
)
STATE_AFTER = re.compile(  # "Governador Valadares - MG", "Antônio Carlos/SC"
    r"[ \u00a0]*[-–/(][ \u00a0]*(?:AC|AL|AP|AM|BA|CE|DF|ES|GO|MA|MT|MS|MG|PA|PB|PR|PE|PI|RJ|RN|RS|RO|RR"
    r"|SC|SP|SE|TO)\b(?![ \u00a0]*\d)"
)
LABEL_AFTER = re.compile(r"[ \u00a0]*:")
LOCATIVE_BEFORE = re.compile(r"(?:^|\s)(?:em|n[oa]s?)\s$", re.IGNORECASE)


@dataclass(frozen=True)
class NameSpan:
    start: int
    end: int
    confidence: float
    reason: str


@dataclass(frozen=True)
class _Match:
    """Words ``first`` to ``last`` are a name. ``sure``: good enough to look for its parts."""

    first: int
    last: int
    sure: bool
    confidence: float
    reason: str


class _Spelling:
    """Letter trigrams, backing off to bigrams and single letters: how much a word is spelled
    like the ones it was built from."""

    BACKOFF = 4.0

    def __init__(self, words: Iterable[str]) -> None:
        self.grams: dict[str, int] = {}
        self.contexts: dict[str, int] = {}
        self.total = 0
        for word in words:
            for before, letter in self._letters(word):
                for gram in (before + letter, before[1] + letter, letter):
                    self.grams[gram] = self.grams.get(gram, 0) + 1
                for context in (before, before[1]):
                    self.contexts[context] = self.contexts.get(context, 0) + 1
                self.total += 1

    @staticmethod
    def _letters(word: str) -> Iterator[tuple[str, str]]:
        padded = f"^^{word}$"
        return ((padded[j - 2 : j], padded[j]) for j in range(2, len(padded)))

    def log_probability(self, word: str) -> float:
        out = 0.0
        for before, letter in self._letters(word):
            p = (self.grams.get(letter, 0) + 0.5) / (self.total + 15.0)
            for context in (before[1], before):
                seen = self.contexts.get(context, 0)
                p = (self.grams.get(context + letter, 0) + self.BACKOFF * p) / (seen + self.BACKOFF)
            out += math.log(p)
        return out


@cache
def _spellings() -> tuple[_Spelling, _Spelling]:
    ordinary = {w for w in NOT_NAMES | SPELLING_NOT_NAMES if len(w) >= 4} - KNOWN_NAMES
    return _Spelling(sorted(KNOWN_NAMES)), _Spelling(sorted(ordinary))


@cache
def _spelled_like_name(word: str) -> float:
    """Log-odds that ``word`` (folded) is spelled like a name rather than like an ordinary word."""
    names, ordinary = _spellings()
    return names.log_probability(word) - ordinary.log_probability(word)


def _is_noun_by_suffix(word: str) -> bool:
    return len(word) > 5 and word not in KNOWN_NAMES and word.endswith(SUFFIXES_OF_WORDS)


def _is_caps(word: str) -> bool:
    """Written in capitals, even when the accented letters were left in lowercase: "JOSé"."""
    plain = [c for c in word if c.isascii() and c.isalpha()]
    return word.isupper() or (len(plain) >= 2 and all(c.isupper() for c in plain))


class _Text:
    """The words of a text: as written, folded, and the gap before each one."""

    def __init__(self, text: str) -> None:
        self.text = text
        words = list(WORD.finditer(text))
        self.size = len(words)
        self.raw = [w.group() for w in words]
        self.start = [w.start() for w in words]
        self.end = [w.end() for w in words]
        self.folded = [fold(w).replace("’", "'") for w in self.raw]
        # Letters next to digits are a code ("SKU IAN7R54"), so they never count as a capitalized word
        self.capital = [
            w.group()[0].isupper()
            and not text[max(0, w.start() - 1) : w.start()].isdigit()
            and not text[w.end() : w.end() + 1].isdigit()
            for w in words
        ]
        self.gaps = [text[e:s] for e, s in zip([0, *self.end], self.start, strict=False)]
        self.lowercase = {
            f for f, w in zip(self.folded, self.raw, strict=True) if len(w) >= 3 and w.islower()
        }

    def joined(self, i: int) -> bool:
        """Only a space between word ``i`` and the one before it."""
        return 0 < i < self.size and self.gaps[i] in SPACES

    def ordinary(self, i: int) -> bool:
        """An unknown word that the text also writes in lowercase."""
        f = self.folded[i]
        return f in self.lowercase and f not in WORDS_ALSO_SURNAMES and not _known(f)

    def stops_name(self, i: int) -> bool:
        f = self.folded[i]
        if f in NOT_NAMES:
            return not (f == "sa" and self.raw[i][-1] in "áÁ")  # "Sá" is a surname, "SA" a company
        return (f in PLACE_PREFIXES and f not in SURNAMES) or _is_noun_by_suffix(f)

    def place_or_company_after(self, i: int) -> bool:
        end = self.end[i]
        return (
            self.text[end : end + 1] in ("/", "@", "_", "\\", "'")
            or STATE_AFTER.match(self.text, end) is not None
            or COMPANY_AFTER.match(self.text, end) is not None
        )

    def opens_sentence(self, i: int) -> bool:
        return i == 0 or self.gaps[i].rstrip(" \u00a0")[-1:] in (".", "!", "?", "\n")

    def used_as_place(self, i: int) -> bool:
        """The word appears somewhere after "em", "no" or "na"."""
        return any(
            self.folded[j] == self.folded[i]
            and LOCATIVE_BEFORE.search(self.text[max(0, self.start[j] - 5) : self.start[j]])
            for j in range(self.size)
        )


def _known(word: str) -> bool:
    return word in KNOWN_NAMES or word in GENERATIONAL


# Places and things named after people


def _is_thing(t: _Text, i: int) -> bool:
    """Word ``i`` starts the name of a street, building or law, or of a town after "comarca de":
    "Rua José", "Av. Presidente Getúlio", "Escola Municipal Ana", "comarca de Raul Soares"."""
    k = i - 1
    while k >= 0 and i - k <= 4 and t.capital[k] and t.folded[k] in TITLES_AND_ADJECTIVES:
        if t.gaps[k + 1] not in SPACES and not INITIAL_GAP.fullmatch(t.gaps[k + 1]):
            return False
        k -= 1
    if k < 0:
        return False
    if t.folded[k] in THINGS:
        return t.gaps[k + 1] in SPACES or INITIAL_GAP.fullmatch(t.gaps[k + 1]) is not None
    return t.folded[k] == "de" and t.joined(k + 1) and t.joined(k) and t.folded[k - 1] in TOWN_NOUNS


def _after_thing(t: _Text, i: int) -> int:
    """The first word after the thing named from word ``i``."""
    j = i + 1
    while j < t.size and (t.gaps[j] in (*SPACES, "-") or _is_initial(t, j - 1, inside=True)):
        f = t.folded[j]
        if f in PERSON_TITLES or f in PARTY_LABELS or not (t.capital[j] or f in INNER_PARTICLES):
            break
        j += 1
    return j


# The words of a name


def _is_initial(t: _Text, i: int, inside: bool = False) -> bool:
    """A capital letter with a period before another word. Inside a name "D." and "E." count too,
    and a particle can follow ("Maria E. de Souza")."""
    if len(t.raw[i]) != 1 or not t.capital[i] or i + 1 >= t.size:
        return False
    if t.folded[i] in PARTICLES and not inside:
        return False
    if not INITIAL_GAP.fullmatch(t.gaps[i + 1]):
        return False
    return t.capital[i + 1] or (inside and t.folded[i + 1] in PARTICLES and len(t.folded[i + 1]) > 1)


def _initials_before(t: _Text, i: int) -> int:
    """Where the initials right before word ``i`` start ("J. J. Costa"), or ``i``."""
    k = i
    while k > 0 and i - k < 3 and _is_initial(t, k - 1):
        start = t.start[k - 1]
        if start > 0 and t.text[start - 1] not in " .\n\u00a0":
            break
        k -= 1
    if any(t.folded[j : j + 2] == ["s", "a"] for j in range(max(0, k - 1), i - 1)):
        return i  # "Banco X S. A. José": the end of a company's name
    return k


def _is_word_surname(t: _Text, i: int) -> bool:
    """ "Brasil" or "Serra" as a surname: right after a known name, and the name ends there or goes
    on with another name."""
    if t.folded[i] not in SURNAMES_ALSO_WORDS or t.folded[i - 1] not in KNOWN_NAMES:
        return False
    if not t.joined(i + 1):
        return True
    following = t.folded[i + 1]
    if following in PARTICLES:
        return following == "e"
    if not t.capital[i + 1]:
        return True
    if following in NOT_NAMES:
        return t.folded[i] not in ("direito", "camara")  # "Direito Civil" is a subject
    return _known(following)


def _goes_on(t: _Text, i: int, first: int, upper: bool) -> bool:  # noqa: PLR0911 - one return per rule
    """Word ``i`` belongs to the name that started at ``first``."""
    gap, word, f = t.gaps[i], t.raw[i], t.folded[i]
    if gap == "-":
        if len(word) < 3 or f in ANY_PARTICLES:
            return False
    elif gap not in SPACES:
        apart = f"{t.folded[i - 1]}'" in ("d'", "sant'") and APOSTROPHE_GAP.fullmatch(gap)
        if i - 1 == first or not (apart or _is_initial(t, i - 1, inside=True)):
            return False
    if _is_initial(t, i, inside=True):
        return True
    if f in PARTICLES or (f in FOREIGN_PARTICLES and word.islower()):
        return f != "e" or (i + 1 < t.size and t.folded[i + 1] in SURNAMES)
    if len(word) == 1:  # an initial without its period: "João B Silva"
        return t.capital[i] and t.joined(i) and t.joined(i + 1) and t.capital[i + 1] and f not in "aox"
    if i - first >= 3 and t.folded[i - 1] in GENERATIONAL and not _known(f):
        return False  # "José Silva Filho Gerou"
    if (t.stops_name(i) or t.ordinary(i)) and not _is_word_surname(t, i):
        return False
    return t.capital[i] and _is_caps(word) == upper


def _name_words(t: _Text, first: int) -> list[int]:
    upper = _is_caps(t.raw[first]) and len(t.raw[first]) > 1
    words = [first]
    for i in range(first + 1, min(t.size, first + MAX_WORDS)):
        if not _goes_on(t, i, first, upper):
            break
        words.append(i)
    while len(words) > 1:
        last = t.folded[words[-1]]
        loose = last in PARTICLES or len(last) == 1 or t.raw[words[-1]].islower()
        # A last word spelled nothing like a name, after at least two known ones
        foreign = (
            len(words) > 2
            and not _known(last)
            and last not in KEEPS_NAME
            and _spelled_like_name(last) <= -7.0
            and sum(t.folded[w] in KNOWN_NAMES for w in words[:-1]) >= 2
        )
        if not (loose or foreign):
            break
        words.pop()
    if len(words) > 1 and LABEL_AFTER.match(t.text, t.end[words[-1]]) and not _known(t.folded[words[-1]]):
        words.pop()  # the next field: "Nome: Ana Souza Telefone: ..."
    return words


# Where a name can start


def _opening(t: _Text, i: int) -> str | None:
    """ "first" for a known first name, "other" for a word that needs a known surname after it."""
    f = t.folded[i]
    if f in PARTICLES or (t.joined(i) and t.folded[i - 1] in PLACES_AND_THINGS):
        return None
    if f in FIRST_NAMES:
        return "first"
    if len(f) < 3 or f in PLACES_AND_THINGS or t.stops_name(i) or t.ordinary(i):
        return None
    if f in SURNAMES and t.joined(i):  # the middle of something else, unless the word before opens
        before = t.folded[i - 1]
        if before in PARTICLES or (t.capital[i - 1] and before not in OPENERS):
            return None
    return "other"


def _introduced(t: _Text, i: int) -> str | None:
    """ "title" after "Dr." or "Ministro", "label" after "Apelante:", reading back over words
    such as "de Direito Substituto"."""
    modified = False
    for k in range(i - 1, max(-1, i - 8), -1):
        if not TITLE_GAP.fullmatch(t.gaps[k + 1]):
            return None
        f = t.folded[k]
        if f in PERSON_TITLES:
            our_lady = k > 0 and t.folded[k - 1] in ("nossa", "nosso")
            return None if our_lady else "title"
        between = t.text[t.end[k] : t.start[i]]
        if f in PARTY_LABELS and not modified:
            return "label" if t.capital[k] and any(c in between for c in ":-–|") else None
        if f in PERSON_LABELS and t.capital[k] and (":" in between or "|" in between):
            return "label"
        if f in TITLE_MODIFIERS:
            modified = True
        elif f not in ARTICLES and not (modified and f in PARTICLES and t.raw[k].islower()):
            return None
    return None


def _can_follow_title(t: _Text, i: int) -> bool:
    f = t.folded[i]
    if len(f) < 2 or f in NOT_AFTER_TITLE or _is_noun_by_suffix(f) or t.ordinary(i):
        return False
    return f not in PLACES_AND_THINGS or _known(f)


def _opens_sentence(t: _Text, i: int, names: Sequence[str]) -> bool:
    """An ordinary capitalized word right before a known first name: "Reclama Maria Souza"."""
    if len(names) < 2 or names[1] not in ONLY_FIRST:
        return False
    if names[0] in KNOWN_NAMES or names[0] in WORDS_ALSO_SURNAMES:
        return False
    return _spelled_like_name(names[0]) < (-2.5 if t.joined(i) else -1.5)


def _accept(  # noqa: PLR0911 - one return per rule
    t: _Text, first: int, last: int, names: Sequence[str], *, opening: str | None, intro: str | None
) -> _Match | None:
    """The strongest rule that takes these words as a name, if any."""
    known_after = any(_known(n) for n in names[1:])
    if opening == "first" and known_after:
        return _Match(first, last, True, 0.9, "known first name followed by known surname")
    if intro == "title" and (len(names) >= 2 or _single_after_title(names[0])):
        sure = len(names) >= 2
        return _Match(first, last, sure, 0.9 if sure else 0.75, "after a person's title")
    if intro == "label" and 2 <= len(names) <= 6 and not PARTY_NOT_PEOPLE & set(names):
        return _Match(first, last, False, 0.85, "after a label for people")
    named = t.text[max(0, t.start[first] - 32) : t.start[first]]
    introduced = any(term in fold(named) for term in CONTEXT["name"])
    if opening == "other" and known_after:
        reason = "capitalized words with a known surname or middle name"
        return _Match(first, last, False, 0.85 if introduced else 0.75, reason)
    if opening == "first" and len(names) >= 2:
        likely = names[0] not in ALONE_NOT_GIVEN or any(_spelled_like_name(n) > -2.0 for n in names[1:])
        if introduced:
            return _Match(first, last, False, 0.85, "known first name, introduced as a name")
        if likely:
            return _Match(first, last, False, 0.7, "known first name followed by capitalized words")
    if len(names) == 1 and names[0] in SURNAMES and _initials_before(t, first) < first:
        return _Match(first, last, False, 0.7, "initials and a known surname")
    return None


def _single_after_title(name: str) -> bool:
    if len(name) < 3:
        return False
    return _known(name) or name in WORDS_ALSO_SURNAMES or _spelled_like_name(name) > -4.0


def _full_names(t: _Text) -> Iterator[_Match]:
    i = 0
    while i < t.size:
        if not t.capital[i]:
            i += 1
            continue
        if t.folded[i] not in PERSON_TITLES and _is_thing(t, i):
            i = _after_thing(t, i)
            continue
        opening = _opening(t, i)
        intro = _introduced(t, _initials_before(t, i)) if _can_follow_title(t, i) else None
        if opening is None and intro is None:
            i += 1
            continue
        words = _name_words(t, i)
        names = [t.folded[w] for w in words if t.folded[w] not in PARTICLES]
        last = words[-1]
        if opening == "other" and intro is None and _opens_sentence(t, i, names):
            i += 1
            continue
        match = _accept(t, i, last, names, opening=opening, intro=intro)
        if match is None or _is_town(t, match, intro):
            i += 1 if match is None else last + 1 - i
            continue
        yield match
        i = last + 1


def _is_town(t: _Text, match: _Match, intro: str | None) -> bool:
    """A town that looks like a person, or a name that a state or a company ending follows."""
    first, last = match.first, match.last
    words = tuple(t.folded[first : last + 1])
    if first > 0 and (t.folded[first - 1], *words) in TOWNS_LIKE_TITLES:
        return True  # "Governador Valadares"
    if intro is None and words in TOWNS_LIKE_PEOPLE:
        return True
    end = t.end[last]
    in_state = intro is None and not match.sure and STATE_AFTER.match(t.text, end)
    return bool(in_state) or COMPANY_AFTER.match(t.text, end) is not None


def _inverted_names(t: _Text) -> Iterator[_Match]:
    """ "SILVA, José Afonso da": a surname in capitals, a comma, then the given names."""
    for k in range(t.size - 1):
        if len(t.raw[k]) < 3 or not t.raw[k].isupper():
            continue
        if t.gaps[k + 1].strip() != "," or "\n" in t.gaps[k + 1]:
            continue
        if t.folded[k + 1] not in FIRST_NAMES or not t.capital[k + 1] or t.raw[k + 1].isupper():
            continue
        first = k - 1 if t.folded[k] in GENERATIONAL and t.joined(k) and t.raw[k - 1].isupper() else k
        if t.folded[first] not in SURNAMES:
            continue
        if (
            first > 0
            and t.gaps[first] in (*SPACES, "-")
            and (t.capital[first - 1] or t.folded[first - 1] in PARTICLES)
        ):
            continue  # the end of a longer name: "JOSÉ DA SILVA, Maria"
        last = _name_words(t, k + 1)[-1]
        after = t.text[t.end[last] :].lstrip()[:1]
        particle = last + 1
        if t.joined(particle) and t.folded[particle] in INNER_PARTICLES and t.raw[particle].islower():
            beyond = t.text[t.end[particle] :].lstrip()[:1]
            if beyond in (".", ";", ","):
                last, after = particle, beyond
        if last == k + 1 and after not in (".", ";", ",", "&", "(", ")"):
            continue
        yield _Match(first, last, True, 0.85, "surname in capitals, comma, first name")


def _parts_alone(t: _Text, full: Sequence[_Match]) -> Iterator[_Match]:
    """ "João" or "Prates" by itself, once the text has the full name."""
    given: set[str] = set()
    family: set[str] = set()
    taken = {w for m in full for w in range(m.first, m.last + 1)}
    for m in full:
        if m.sure and m.last > m.first:
            by_comma = m.reason.startswith("surname in capitals")
            given.add(t.folded[m.first + 1 if by_comma else m.first])
            family.add(t.folded[m.first if by_comma else m.last])
    single = {f for f in given if len(f) >= 4 and f in ONLY_FIRST - ALONE_NOT_GIVEN}
    surnames = {f for f in family - NOT_FAMILY if len(f) >= 4 and not _is_noun_by_suffix(f)}
    surnames = {f for f in surnames if f in SURNAMES or (f not in NOT_NAMES and _spelled_like_name(f) > 0)}
    wanted = (single | surnames) - t.lowercase
    for i in range(t.size):
        f = t.folded[i]
        if f not in wanted or i in taken or not t.capital[i]:
            continue
        if _is_thing(t, i) or not _stands_alone(t, i):
            continue
        if t.place_or_company_after(i) or (f in surnames and t.used_as_place(i)):
            continue
        yield _Match(i, i, False, 0.65, "part of a full name found in the same text")


def _stands_alone(t: _Text, i: int) -> bool:
    """No capitalized neighbour that would make it part of something else."""
    if i > 0:
        gap, before = t.gaps[i], t.folded[i - 1]
        if gap in (*SPACES, "-", "'"):
            if before in PLACES_AND_THINGS or before in LOCATIVES:
                return False
            opens = t.folded[i] in FIRST_NAMES and not _known(before) and t.opens_sentence(i - 1)
            if t.capital[i - 1] and before not in BEFORE_ALONE and not opens:
                return False  # "Shopping Joana", but not "Depois Joana ligou"
            if before in PARTICLES and i > 1 and (t.capital[i - 2] or t.folded[i - 2] in PLACES_AND_THINGS):
                return False
        elif gap[-1:] in ("/", "@", "_", "&"):
            return False
    if i + 1 < t.size and t.gaps[i + 1] in (*SPACES, "-"):
        return not t.capital[i + 1] and t.folded[i + 1] not in INNER_PARTICLES
    return True


def find_names(text: str) -> list[NameSpan]:
    """The names in ``text``, in reading order, without overlaps."""
    t = _Text(text)
    inverted = list(_inverted_names(t))
    taken = {w for m in inverted for w in range(m.first, m.last + 1)}
    full = [m for m in _full_names(t) if taken.isdisjoint(range(m.first, m.last + 1))]
    matches = [*inverted, *full]
    matches += _parts_alone(t, matches)
    spans: list[NameSpan] = []
    for m in sorted(matches, key=lambda m: m.first):
        start = t.start[_initials_before(t, m.first)]
        end = t.end[m.last]
        if t.folded[m.last] == "jr" and text[end : end + 1] == ".":
            end += 1
        if spans and start < spans[-1].end:
            start = t.start[m.first]
        spans.append(NameSpan(start, end, m.confidence, m.reason))
    return spans
