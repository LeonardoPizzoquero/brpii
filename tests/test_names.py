"""Names in everyday and legal text. Every person here is fictional."""

from itertools import pairwise

import pytest

from brpii import scan
from brpii.names import find_names


def names(text: str) -> list[str]:
    return [text[n.start : n.end] for n in find_names(text)]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Obrigado, Dr. Paulo!", ["Paulo"]),
        ("Nome: Uirá Tabajara Cunhambebe", ["Uirá Tabajara Cunhambebe"]),
        ("Cliente: MARIA DO SOCORRO FEITOSA Telefone: 11 98888-7777", ["MARIA DO SOCORRO FEITOSA"]),
        ("Nome: Ana Souza Telefone: 3333-4444", ["Ana Souza"]),
        ("SILVA, José Afonso da. Curso de Direito", ["SILVA, José Afonso da"]),
        ("o Ministro Gen Ex Dilermando Prates votou", ["Dilermando Prates"]),
        ("Juiz de Direito Substituto Benedito Prates", ["Benedito Prates"]),
        ("Rel. J. J. Prates", ["J. J. Prates"]),
        ("Maria E. de Souza e Silva assinou", ["Maria E. de Souza e Silva"]),
        ("Assinado por José Prates Filho Gerou dúvida", ["José Prates Filho"]),
        ("Autora: Josefa Brasil", ["Josefa Brasil"]),
        ("Reclama Maria Souza do atraso", ["Maria Souza"]),
        ("Ana Prates Jr. chegou", ["Ana Prates Jr."]),
        ("João B Prates pagou", ["João B Prates"]),
        ("Marco della Rocca falou", ["Marco della Rocca"]),
        ("José Sant ' Anna pagou", ["José Sant ' Anna"]),
    ],
)
def test_finds(text: str, expected: list[str]) -> None:
    assert names(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "Feliz Natal e Boas Festas a todos",
        "Moro na Rua Dr. José Prates, perto da Escola Municipal Ana Prates",
        "A Lei Maria da Penha e o Estádio Mário Filho",
        "comarca de Raul Soares e Governador Valadares - MG",
        "Nota da JOSÉ PRATES LTDA e do Banco Souza S.A.",
        "Nossa Senhora Aparecida",
        "Troca de Senha do Portal do Cliente",
        "Produto: Tênis Nike Air Max Vermelho, tamanho 42",
        "Universidade Federal de Santa Catarina, Ciência da Computação",
        "Réu: Mato Grosso Telecom",
        "SKU IAN7R54 em estoque",
        "",
        "123 456",
    ],
)
def test_leaves_alone(text: str) -> None:
    assert names(text) == []


def test_part_of_a_name_already_seen() -> None:
    text = "Joana Benedita Prates ligou. Depois Joana mandou e-mail, e Prates confirmou."
    assert names(text) == ["Joana Benedita Prates", "Joana", "Prates"]
    assert names("Depois Joana mandou e-mail.") == []  # alone, a first name proves nothing


def test_a_part_that_is_also_a_place_is_left_alone() -> None:
    text = "Joana Benedita Prates mora em Prates. A cidade de Prates é pequena."
    assert names(text) == ["Joana Benedita Prates"]


def test_every_name_says_why() -> None:
    text = "Dr. Paulo, SILVA, José. Maria Prates; Réu: Uirá Cunhambebe. Rel. J. Prates"
    findings = scan(text, kinds=["name"])
    assert len(findings) == 5
    assert all(f.reason and 0.5 <= f.confidence < 1 for f in findings)


def test_findings_do_not_overlap_and_stay_inside() -> None:
    text = "Min. J. J. Prates e SOUZA, Ana. J. J. Prates; Ana Souza - Ana-Maria Souza E. E. D'Ávila"
    spans = find_names(text)
    assert all(0 <= a.start < a.end <= b.start for a, b in pairwise(spans))
