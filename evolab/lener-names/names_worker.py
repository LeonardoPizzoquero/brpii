"""python -I names_worker.py CANDIDATE TEXTS_DIR -> prints RESULT {json}

Runs the candidate's find_names() on every document of one split, in a process of
its own. It is given the texts folder only, never the truth folder.
"""

import importlib.util
import json
import sys
import time
from pathlib import Path


def main() -> None:
    candidate, texts_dir = sys.argv[1:3]
    spec = importlib.util.spec_from_file_location("candidate", candidate)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {candidate}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    results = {}
    for path in sorted(Path(texts_dir).glob("*.txt")):
        text = path.read_text(encoding="utf-8")
        start = time.perf_counter()
        spans = [[int(s), int(e)] for s, e in module.find_names(text)]
        results[path.stem] = {"spans": spans, "seconds": time.perf_counter() - start}
    print("RESULT " + json.dumps(results), flush=True)


if __name__ == "__main__":
    main()
