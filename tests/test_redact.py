from __future__ import annotations

import pytest
from brmatch import validate_cnpj, validate_cpf

from brpii.detect import cns_valid, luhn_valid, scan
from brpii.redact import redact

TEXT = (
    "Sou Maria Aparecida da Silva, CPF 529.982.247-25, tel (11) 98765-4321, e-mail maria.silva@gmail.com, "
    "Rua das Flores, 120. Cartão 4111 1111 1111 1111. Placa BRA2E19. CNPJ 12.ABC.345/01DE-35. "
    "Nascida em 12/03/1985."
)


def test_label_style_in_both_languages() -> None:
    assert redact("CPF 529.982.247-25 e (11) 98765-4321").text == "CPF [CPF] e [PHONE]"
    assert redact("CPF 529.982.247-25 e (11) 98765-4321", lang="pt-BR").text == "CPF [CPF] e [TELEFONE]"


def test_partial_style_keeps_what_brazil_usually_shows() -> None:
    masked = redact(TEXT, "partial").text
    assert "***.982.247-**" in masked  # gov.br style
    assert "(11) *****-4321" in masked
    assert "m***@gmail.com" in masked
    assert "**** **** **** 1111" in masked
    assert "[NAME]" in masked
    for secret in ("529.982.247-25", "98765-4321", "maria.silva", "Maria Aparecida", "BRA2E19"):
        assert secret not in masked


def test_pseudonyms_are_valid_consistent_and_keyed() -> None:
    masked = redact(TEXT, "pseudonym", key="team-key").text
    found = {f.kind: f.text for f in scan(masked)}
    # Every fake is detected again as the same kind: same format, valid check digits.
    assert set(found) >= {"name", "cpf", "phone", "email", "address", "card", "plate", "cnpj", "birth_date"}
    assert validate_cpf(found["cpf"]).valid
    assert validate_cnpj(found["cnpj"]).valid
    assert luhn_valid("".join(c for c in found["card"] if c.isdigit()))
    assert found["email"].endswith("@example.com")
    assert found["phone"].startswith("(11) 9")  # area code kept, number replaced
    assert "529.982.247-25" not in masked
    # Same value, same key: same fake, whatever the formatting.
    a = redact("CPF 529.982.247-25", "pseudonym", key="team-key").text
    b = redact("cpf 52998224725", "pseudonym", key="team-key").text
    assert "".join(c for c in a if c.isdigit()) == "".join(c for c in b if c.isdigit())
    assert redact("CPF 529.982.247-25", "pseudonym", key="other").text != a


def test_pseudonym_without_key_is_consistent_within_one_text() -> None:
    masked = redact("CPF 529.982.247-25, de novo CPF 529.982.247-25", "pseudonym").text
    first, second = (f.text for f in scan(masked))
    assert first == second


def test_fake_sus_card_and_names_keep_their_shape() -> None:
    masked = redact("JOSE CARLOS DE OLIVEIRA ligou", "pseudonym", key="k").text
    words = masked.split()
    assert words[2] == "DE"
    assert all(w.isupper() for w in words[:4])
    cns = "7" + "0" * 14
    while not cns_valid(cns):
        cns = str(int(cns) + 1)
    masked = redact(f"cartão SUS {cns}", "pseudonym", key="k").text
    fake = masked.split()[-1]
    assert cns_valid(fake)
    assert fake != cns


def test_nothing_to_mask_and_bad_style() -> None:
    assert redact("sem dados pessoais aqui").text == "sem dados pessoais aqui"
    with pytest.raises(ValueError, match="unknown style"):
        redact("x", "blur")
