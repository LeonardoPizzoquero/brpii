"""Baseline: brpii's own name detector, unchanged."""

from brpii.detect import scan


def find_names(text: str) -> list[tuple[int, int]]:
    return [(f.start, f.end) for f in scan(text, kinds=["name"])]
