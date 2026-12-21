"""Detection. Documents are public examples (CPF 529.982.247-25, the Receita Federal's
alphanumeric CNPJ 12.ABC.345/01DE-35, the Visa test card) or generated here; no real data."""

from __future__ import annotations

import random

import pytest

from brpii.detect import cns_valid, luhn_valid, pis_valid, scan, voter_id_valid


def pis_number(base: str) -> str:
    total = sum(int(d) * w for d, w in zip(base, (3, 2, 9, 8, 7, 6, 5, 4, 3, 2), strict=True))
    check = 11 - total % 11
    return base + str(0 if check >= 10 else check)


def voter_id(base8: str, state: str) -> str:
    def check(total: int) -> int:
        rest = total % 11
        if rest == 10:
            return 0
        return 1 if rest == 0 and state in ("01", "02") else rest

    first = check(sum(int(base8[i]) * (i + 2) for i in range(8)))
    second = check(int(state[0]) * 7 + int(state[1]) * 8 + first * 9)
    return f"{base8}{state}{first}{second}"


def cns_number(rng: random.Random) -> str:
    while True:
        candidate = "7" + "".join(str(rng.randrange(10)) for _ in range(14))
        if cns_valid(candidate):
            return candidate


def kinds(text: str, **kwargs: object) -> list[tuple[str, str]]:
    return [(f.kind, f.text) for f in scan(text, **kwargs)]  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("CPF 529.982.247-25.", [("cpf", "529.982.247-25")]),
        ("cpf: 52998224725", [("cpf", "52998224725")]),
        ("CNPJ 12.ABC.345/01DE-35", [("cnpj", "12.ABC.345/01DE-35")]),
        ("empresa 11.222.333/0001-81", [("cnpj", "11.222.333/0001-81")]),
        ("escreva para ana.lima+nf@empresa.com.br hoje", [("email", "ana.lima+nf@empresa.com.br")]),
        ("ligue (11) 98765-4321", [("phone", "(11) 98765-4321")]),
        ("whatsapp +55 21 99876-5432", [("phone", "+55 21 99876-5432")]),
        ("tel. 3456-7890", [("phone", "3456-7890")]),
        ("CEP 01310-100, São Paulo", [("cep", "01310-100")]),
        ("cep 01310100", [("cep", "01310100")]),
        ("cartão 4111 1111 1111 1111", [("card", "4111 1111 1111 1111")]),
        ("placa BRA2E19", [("plate", "BRA2E19")]),
        ("placa antiga ABC-1234", [("plate", "ABC-1234")]),
        ("Rua das Flores, 120 - apto 42", [("address", "Rua das Flores, 120 - apto 42")]),
        ("Av. Paulista 1578", [("address", "Av. Paulista 1578")]),
        ("data de nascimento: 12/03/1985.", [("birth_date", "12/03/1985")]),
    ],
)
def test_detects_each_kind(text: str, expected: list[tuple[str, str]]) -> None:
    assert kinds(text) == expected


def test_documents_with_check_digits() -> None:
    rng = random.Random(1)
    pis = pis_number("".join(str(rng.randrange(10)) for _ in range(10)))
    assert pis_valid(pis)
    assert kinds(f"PIS {pis}") == [("pis", pis)]
    title = voter_id("10234567", "01")
    assert voter_id_valid(title)
    assert kinds(f"título de eleitor {title}") == [("voter_id", title)]
    cns = cns_number(rng)
    spaced = f"{cns[:3]} {cns[3:7]} {cns[7:11]} {cns[11:]}"
    assert kinds(f"cartão SUS {spaced}") == [("cns", spaced)]
    assert luhn_valid("4111111111111111")
    assert not luhn_valid("4111111111111112")


@pytest.mark.parametrize(
    "text",
    [
        "CPF 529.982.247-26",  # wrong check digit, but labelled: still personal data (mistyped)
    ],
)
def test_mistyped_documents_are_flagged_with_low_confidence(text: str) -> None:
    (finding,) = scan(text)
    assert finding.kind == "cpf"
    assert finding.confidence < 0.7
    assert "mistyped" in finding.reason


@pytest.mark.parametrize(
    "text",
    [
        "pedido 98765432100 enviado",  # valid CPF check digits by chance, but labelled as an order
        "protocolo 123456789012345",
        "valor R$ 1.234,56 em 21/12/2026",  # amount and a date without birth context
        "código 52998224726",  # 11 digits, wrong check digits, no CPF label
        "lote 20261221",  # 8 digits without the CEP label
        "nota fiscal 11.222.333/0001-80",  # CNPJ shape, wrong check digits
        "versão 1.2.3 de 2024",
        "ABC1D23 é o código do produto",  # plate shape, flagged only with lower confidence
    ],
)
def test_hard_negatives_are_not_flagged_by_default(text: str) -> None:
    flagged = [f for f in scan(text) if f.confidence >= 0.8]
    assert flagged == []


@pytest.mark.parametrize(
    ("text", "name"),
    [
        ("Olá, sou a Maria Aparecida da Silva.", "Maria Aparecida da Silva"),
        ("CLIENTE: JOSE CARLOS DE OLIVEIRA FILHO SOLICITOU", "JOSE CARLOS DE OLIVEIRA FILHO"),
        ("Ontem Ana Souza e Silva ligou", "Ana Souza e Silva"),
        ("Nome: Luiz Inácio Pereira", "Luiz Inácio Pereira"),
        ("falei com João Pedro Albuquerque", "João Pedro Albuquerque"),
    ],
)
def test_names(text: str, name: str) -> None:
    assert ("name", name) in kinds(text)


@pytest.mark.parametrize(
    "text",
    [
        "Moro em São Paulo e Santa Catarina",
        "Rio de Janeiro",
        "Maria",
        "Banco do Brasil",
        "Santa Maria Goretti",
    ],
)
def test_places_and_single_words_are_not_names(text: str) -> None:
    assert [f for f in scan(text) if f.kind == "name"] == []


def test_overlaps_resolve_to_the_most_specific_finding() -> None:
    found = kinds("Rua Maria Antônia, 294")
    assert found == [("address", "Rua Maria Antônia, 294")]


def test_kinds_filter_and_confidence_threshold() -> None:
    text = "CPF 529.982.247-25 e e-mail a@b.com"
    assert kinds(text, kinds=["email"]) == [("email", "a@b.com")]
    assert kinds("ABC1D23", min_confidence=0.9) == []
    assert kinds("ABC1D23", min_confidence=0.5) == [("plate", "ABC1D23")]
    with pytest.raises(ValueError, match="unknown kinds"):
        scan(text, kinds=["passport"])


def test_findings_are_in_reading_order_with_offsets() -> None:
    text = "a@b.com e CPF 529.982.247-25"
    findings = scan(text)
    assert [f.start for f in findings] == sorted(f.start for f in findings)
    for f in findings:
        assert text[f.start : f.end] == f.text
        assert 0 < f.confidence <= 1
        assert f.reason


@pytest.mark.parametrize(
    ("text", "name"),
    [
        (
            "Relator: Min. CARLOS EDUARDO BRZEZINSKI.",
            "CARLOS EDUARDO BRZEZINSKI",
        ),  # unknown surname, all caps
        ("Conforme Zacarias Antônio Mendel ensina", "Zacarias Antônio Mendel"),  # unknown first name
        ("GABINETE DA DESEMBARGADORA MARIA IVANILDE", "MARIA IVANILDE"),  # role words stay out
    ],
)
def test_names_in_legal_style_text(text: str, name: str) -> None:
    assert ("name", name) in kinds(text)


@pytest.mark.parametrize(
    "text",
    [
        "aplica-se a Lei Maria da Penha ao caso",
        "condenação por DANOS MORAIS",
        "PRAZO DE CINCO DIAS",
        "Tribunal do Júri São Paulo",
        "Rodovia Castelo Branco, sentido capital",
    ],
)
def test_laws_institutions_and_legal_phrases_are_not_names(text: str) -> None:
    assert [f.text for f in scan(text) if f.kind == "name"] == []
