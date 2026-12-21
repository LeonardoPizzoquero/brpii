"""brpii: find and mask Brazilian personal data in text and spreadsheets."""

from brpii.detect import KINDS, Finding, scan
from brpii.redact import STYLES, Redaction, redact
from brpii.tables import ColumnReport, redact_table, scan_cell, scan_table

__all__ = [
    "KINDS",
    "STYLES",
    "ColumnReport",
    "Finding",
    "Redaction",
    "redact",
    "redact_table",
    "scan",
    "scan_cell",
    "scan_table",
]
__version__ = "0.1.0"
