"""MCP server: lets an AI agent check and mask Brazilian personal data before it stores,
shares or sends a text or a table anywhere, including to another model."""

from __future__ import annotations

from typing import Any

from mcp.server import MCPServer

from brpii.detect import DEFAULT_MIN_CONFIDENCE, scan
from brpii.redact import redact
from brpii.tables import redact_table, scan_table

mcp = MCPServer("brpii")
options = {"ner": False}  # set by ``run``: the person starting the server decides, not the agent


@mcp.tool(structured_output=True)
def find_personal_data(
    text: str, kinds: list[str] | None = None, min_confidence: float = DEFAULT_MIN_CONFIDENCE
) -> dict[str, Any]:
    """Find Brazilian personal data in a text: CPF, CNPJ, e-mail, phone, CEP, payment card,
    PIS/NIS, voter ID, SUS card, vehicle plate, person name, address, birth date.

    Each finding has kind, start/end offsets, the text, a confidence from 0 to 1 and the reason
    (check digits, format, or a context word such as "CPF:"). Numbers with check digits are
    validated, so order numbers and amounts are not flagged by shape alone."""
    findings = scan(text, kinds, min_confidence, ner=options["ner"])
    return {"count": len(findings), "findings": [f.to_dict() for f in findings]}


@mcp.tool(structured_output=True)
def mask_personal_data(
    text: str,
    style: str = "label",
    key: str | None = None,
    lang: str = "en",
    kinds: list[str] | None = None,
) -> dict[str, Any]:
    """Mask Brazilian personal data in a text before sharing it.

    style: "label" ([CPF], [NAME]...), "partial" (***.456.789-**, (11) *****-4321) or
    "pseudonym" (a consistent fake with valid check digits; pass the same key to get the same
    fakes across calls). lang "pt-BR" gives Portuguese labels ([NOME], [TELEFONE])."""
    result = redact(text, style, kinds=kinds, key=key, lang=lang, ner=options["ner"])
    return {"text": result.text, "masked": len(result.findings)}


@mcp.tool(structured_output=True)
def find_personal_data_in_table(rows: list[dict[str, str]]) -> dict[str, Any]:
    """Per column of a table (a list of row dicts): how many cells hold personal data, and of
    which kinds. Column names count as context: a column called "CPF" says what its numbers are."""
    reports = scan_table(rows, ner=options["ner"])
    return {"columns": [{**r.__dict__, "share": round(r.share, 4)} for r in reports]}


@mcp.tool(structured_output=True)
def mask_personal_data_in_table(
    rows: list[dict[str, str]], style: str = "label", key: str | None = None, lang: str = "en"
) -> dict[str, Any]:
    """The same table with personal data masked in every cell. With style "pseudonym" the same
    value gets the same fake everywhere, so joins between tables still work."""
    return {"rows": redact_table(rows, style, key=key, lang=lang, ner=options["ner"])}


def run(ner: bool = False) -> None:
    options["ner"] = ner
    mcp.run()


if __name__ == "__main__":
    run()
