"""Command-line interface.

brpii scan message.txt                       # what personal data is in a text
brpii scan customers.csv --lang pt-BR        # per column, for spreadsheets
brpii redact message.txt --style partial     # mask it
brpii redact customers.csv --style pseudonym --key "$BRPII_KEY" -o shared.csv
brpii mcp
"""

from __future__ import annotations

import argparse
import io
import json
import os
import sys
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

from brpii import ner
from brpii.detect import DEFAULT_MIN_CONFIDENCE, KINDS, Finding, scan
from brpii.redact import STYLES, mask_value, redact
from brpii.tables import read_csv, redact_table, scan_table, to_csv

LANGUAGES = ("en", "pt-BR")
KEY_ENV = "BRPII_KEY"
NER_HELP = "also look for names with the optional model (see: brpii ner-download)"
MESSAGES = {
    "en": {
        "found": "{count} findings: {summary}",
        "none": "No personal data found.",
        "column": "{column}: {flagged} of {cells} cells ({share}) {kinds}",
        "clean_column": "{column}: no personal data in {cells} cells",
        "model_ready": "Name model ready in {folder}. Use it with --ner.",
        "error": "error: {message}",
    },
    "pt-BR": {
        "found": "{count} ocorrências: {summary}",
        "none": "Nenhum dado pessoal encontrado.",
        "column": "{column}: {flagged} de {cells} células ({share}) {kinds}",
        "clean_column": "{column}: nenhum dado pessoal em {cells} células",
        "model_ready": "Modelo de nomes pronto em {folder}. Use com --ner.",
        "error": "erro: {message}",
    },
}


def _t(lang: str, key: str, **values: object) -> str:
    return MESSAGES[lang][key].format(**values)


def _read(path: str) -> str:
    return sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8-sig")


def _is_table(path: str) -> bool:
    return path != "-" and Path(path).suffix.lower() == ".csv"


def _kinds(arg: str | None) -> list[str] | None:
    return [k.strip() for k in arg.split(",") if k.strip()] if arg else None


def _line_col(text: str, offset: int) -> tuple[int, int]:
    line = text.count("\n", 0, offset) + 1
    return line, offset - (text.rfind("\n", 0, offset) + 1) + 1


def render_findings(text: str, findings: Sequence[Finding], lang: str, show_values: bool) -> str:
    if not findings:
        return _t(lang, "none")
    counts = Counter(f.kind for f in findings)
    lines = [_t(lang, "found", count=len(findings), summary=", ".join(f"{k} {n}" for k, n in counts.items()))]
    labels = {kind: kind.upper() for kind in KINDS}
    for f in findings:
        line, col = _line_col(text, f.start)
        value = f.text if show_values else mask_value(f, "partial", labels, b"")
        lines.append(f"  {line}:{col}  {f.kind:<10} {f.confidence:.2f}  {value}  ({f.reason})")
    return "\n".join(lines)


def cmd_scan(args: argparse.Namespace) -> int:
    kinds = _kinds(args.kinds)
    if _is_table(args.file):
        rows, _ = read_csv(Path(args.file))
        reports = scan_table(rows, kinds, args.min_confidence, ner=args.ner)
        if args.json:
            print(
                json.dumps([{**r.__dict__, "share": round(r.share, 4)} for r in reports], ensure_ascii=False)
            )
            return 0
        for r in reports:
            if r.flagged:
                kinds_text = ", ".join(f"{k} {n}" for k, n in r.kinds.items())
                share = f"{100 * r.share:.0f}%"
                print(
                    _t(
                        args.lang,
                        "column",
                        column=r.column,
                        flagged=r.flagged,
                        cells=r.cells,
                        share=share,
                        kinds=kinds_text,
                    )
                )
            else:
                print(_t(args.lang, "clean_column", column=r.column, cells=r.cells))
        return 0
    text = _read(args.file)
    findings = scan(text, kinds, args.min_confidence, ner=args.ner)
    if args.json:
        print(json.dumps([f.to_dict() for f in findings], ensure_ascii=False))
    else:
        print(render_findings(text, findings, args.lang, args.show_values))
    return 0


def cmd_redact(args: argparse.Namespace) -> int:
    kinds = _kinds(args.kinds)
    key = args.key or os.environ.get(KEY_ENV)
    if _is_table(args.file):
        rows, delimiter = read_csv(Path(args.file))
        masked = redact_table(
            rows,
            args.style,
            kinds=kinds,
            min_confidence=args.min_confidence,
            key=key,
            lang=args.lang,
            ner=args.ner,
        )
        output = to_csv(masked, delimiter)
    else:
        output = redact(
            _read(args.file),
            args.style,
            kinds=kinds,
            min_confidence=args.min_confidence,
            key=key,
            lang=args.lang,
            ner=args.ner,
        ).text
    if args.output:
        Path(args.output).write_text(output, encoding="utf-8")
    else:
        sys.stdout.write(output)
    return 0


def cmd_ner_download(args: argparse.Namespace) -> int:
    folder = ner.download()
    print(_t(args.lang, "model_ready", folder=folder))
    return 0


def cmd_mcp(args: argparse.Namespace) -> int:
    from brpii.mcp_server import run  # noqa: PLC0415 - mcp is an optional dependency

    run(ner=args.ner)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="brpii", description="Find and mask Brazilian personal data in text and spreadsheets."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    def common(p: argparse.ArgumentParser) -> None:
        p.add_argument("file", help="text file, CSV (detected by the .csv extension), or - for stdin")
        p.add_argument("--kinds", help=f"comma-separated subset of: {', '.join(KINDS)}")
        p.add_argument(
            "--min-confidence",
            type=float,
            default=DEFAULT_MIN_CONFIDENCE,
            help=f"ignore findings below this confidence (default: {DEFAULT_MIN_CONFIDENCE})",
        )
        p.add_argument("--ner", action="store_true", help=NER_HELP)
        p.add_argument("--lang", choices=LANGUAGES, default="en", help="messages and labels language")

    scan_cmd = sub.add_parser("scan", help="report the personal data in a text or CSV")
    common(scan_cmd)
    scan_cmd.add_argument("--json", action="store_true", help="machine-readable output")
    scan_cmd.add_argument(
        "--show-values", action="store_true", help="print found values in full (masked by default)"
    )
    scan_cmd.set_defaults(handler=cmd_scan)

    redact_cmd = sub.add_parser("redact", help="mask the personal data in a text or CSV")
    common(redact_cmd)
    redact_cmd.add_argument("--style", choices=STYLES, default="label", help="label, partial or pseudonym")
    redact_cmd.add_argument(
        "--key", help=f"secret for repeatable pseudonyms (or set ${KEY_ENV}); random if omitted"
    )
    redact_cmd.add_argument("-o", "--output", help="write here instead of stdout")
    redact_cmd.set_defaults(handler=cmd_redact)

    fetch = sub.add_parser("ner-download", help="fetch the optional name model (110 MB, once)")
    fetch.add_argument("--lang", choices=LANGUAGES, default="en", help="messages language")
    fetch.set_defaults(handler=cmd_ner_download)

    mcp = sub.add_parser("mcp", help="run the MCP server over stdio")
    mcp.add_argument("--ner", action="store_true", help=NER_HELP)
    mcp.set_defaults(handler=cmd_mcp, lang="en")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):  # keep accents intact on Windows pipes
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = build_parser().parse_args(argv)
    try:
        return int(args.handler(args))
    except (ValueError, OSError) as exc:
        print(_t(args.lang, "error", message=exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
