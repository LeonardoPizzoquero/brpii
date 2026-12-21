from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest

from brpii.cli import main
from brpii.tables import read_csv, redact_table, scan_cell, scan_table, to_csv

ROWS = [
    {
        "Nome": "Ana",
        "CPF": "52998224725",
        "Telefone": "11987654321",
        "Obs": "cliente desde 2019",
        "Pedido": "98765432100",
    },
    {
        "Nome": "Joao Pedro Lima",
        "CPF": "529.982.247-25",
        "Telefone": "(21) 3456-7890",
        "Obs": "ligar para a Maria Souza",
        "Pedido": "12345",
    },
]


def test_scan_table_reads_column_names_as_context() -> None:
    reports = {r.column: r for r in scan_table(ROWS)}
    assert reports["Nome"].kinds == {"name": 2}
    assert reports["CPF"].kinds == {"cpf": 2}
    assert reports["Telefone"].kinds == {"phone": 2}
    assert reports["Obs"].kinds == {"name": 1}
    assert reports["Obs"].share == 0.5
    assert reports["Pedido"].flagged == 0  # the header says these numbers are orders
    assert scan_table([]) == []


def test_scan_cell_offsets_are_relative_to_the_cell() -> None:
    (finding,) = scan_cell("Contato", "ligar (11) 98765-4321")
    assert finding.kind == "phone"
    assert "ligar (11) 98765-4321"[finding.start : finding.end] == "(11) 98765-4321"
    assert scan_cell("Endereço", "Rua sem número")[0].kind == "address"
    assert scan_cell("Nome", "   ") == []


def test_redact_table_keeps_joins_with_pseudonyms() -> None:
    masked = redact_table(ROWS, "pseudonym", key="k")
    assert masked[0]["CPF"] != ROWS[0]["CPF"]
    digits = ["".join(c for c in row["CPF"] if c.isdigit()) for row in masked]
    assert digits[0] == digits[1]  # the same CPF in two rows gets the same fake
    assert masked[0]["Pedido"] == "98765432100"
    labelled = redact_table(ROWS, "label", lang="pt-BR")
    assert labelled[1]["Obs"] == "ligar para a [NOME]"
    with pytest.raises(ValueError, match="unknown style"):
        redact_table(ROWS, "blur")


def test_csv_round_trip_keeps_the_delimiter(tmp_path: Path) -> None:
    path = tmp_path / "clientes.csv"
    path.write_text("nome;cpf\nAna Lima;529.982.247-25\n", encoding="utf-8")
    rows, delimiter = read_csv(path)
    assert delimiter == ";"
    assert to_csv(redact_table(rows), delimiter) == "nome;cpf\n[NAME];[CPF]\n"
    assert to_csv([]) == ""


def run(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str, str]:
    code = main(list(argv))
    out, err = capsys.readouterr()
    return code, out, err


def test_cli_scan_text_masks_values_unless_asked(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    path = tmp_path / "msg.txt"
    path.write_text("Cliente: Joao Pedro Lima\nCPF 529.982.247-25\n", encoding="utf-8")
    code, out, _ = run(capsys, "scan", str(path), "--lang", "pt-BR")
    assert code == 0
    assert "2 ocorrências: name 1, cpf 1" in out
    assert "2:5" in out  # line:column of the CPF
    assert "529.982.247-25" not in out
    _, out, _ = run(capsys, "scan", str(path), "--show-values")
    assert "529.982.247-25" in out
    _, out, _ = run(capsys, "scan", str(path), "--json", "--kinds", "cpf")
    assert [f["kind"] for f in json.loads(out)] == ["cpf"]
    empty = tmp_path / "empty.txt"
    empty.write_text("nada aqui", encoding="utf-8")
    _, out, _ = run(capsys, "scan", str(empty))
    assert "No personal data found." in out


def test_cli_scan_and_redact_csv(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    path = tmp_path / "clientes.csv"
    path.write_text("nome,cpf,cidade\nAna Lima,529.982.247-25,Recife\n", encoding="utf-8")
    code, out, _ = run(capsys, "scan", str(path))
    assert code == 0
    assert "nome: 1 of 1 cells (100%) name 1" in out
    assert "cidade: no personal data in 1 cells" in out
    _, out, _ = run(capsys, "scan", str(path), "--json")
    assert {c["column"]: c["flagged"] for c in json.loads(out)} == {"nome": 1, "cpf": 1, "cidade": 0}
    output = tmp_path / "shared.csv"
    code, _, _ = run(capsys, "redact", str(path), "--style", "partial", "-o", str(output))
    assert code == 0
    assert output.read_text(encoding="utf-8") == "nome,cpf,cidade\n[NAME],***.982.247-**,Recife\n"


def test_cli_redact_text_with_key_from_environment(
    capsys: pytest.CaptureFixture[str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "msg.txt"
    path.write_text("CPF 529.982.247-25", encoding="utf-8")
    monkeypatch.setenv("BRPII_KEY", "k")
    _, first, _ = run(capsys, "redact", str(path), "--style", "pseudonym")
    _, second, _ = run(capsys, "redact", str(path), "--style", "pseudonym")
    assert first == second != "CPF 529.982.247-25"


def test_cli_errors_exit_with_code_2(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    code, _, err = run(capsys, "scan", str(tmp_path / "missing.txt"))
    assert code == 2
    assert err.startswith("error:")
    path = tmp_path / "msg.txt"
    path.write_text("x", encoding="utf-8")
    code, _, err = run(capsys, "scan", str(path), "--kinds", "passport", "--lang", "pt-BR")
    assert code == 2
    assert err.startswith("erro:")


def test_mcp_tools() -> None:
    pytest.importorskip("mcp")
    from mcp import Client

    from brpii.mcp_server import mcp

    async def go() -> None:
        async with Client(mcp) as client:
            names = {t.name for t in (await client.list_tools()).tools}
            assert names == {
                "find_personal_data",
                "mask_personal_data",
                "find_personal_data_in_table",
                "mask_personal_data_in_table",
            }
            res = await client.call_tool("find_personal_data", {"text": "CPF 529.982.247-25"})
            assert res.structured_content["count"] == 1
            res = await client.call_tool(
                "mask_personal_data", {"text": "CPF 529.982.247-25", "lang": "pt-BR"}
            )
            assert res.structured_content == {"text": "CPF [CPF]", "masked": 1}
            rows = [{"cpf": "529.982.247-25"}]
            res = await client.call_tool("find_personal_data_in_table", {"rows": rows})
            assert res.structured_content["columns"][0]["kinds"] == {"cpf": 1}
            res = await client.call_tool("mask_personal_data_in_table", {"rows": rows})
            assert res.structured_content["rows"] == [{"cpf": "[CPF]"}]

    asyncio.run(go())
