# lener-names

Find **person names** in Brazilian court documents, the hardest detector in brpii. The data is
[LeNER-Br](https://github.com/peluz/lener-br) (MIT license), annotated by researchers at the
University of Brasília. The baseline is brpii's own name detector.

## Contract

One Python file with:

```python
def find_names(text: str) -> list[tuple[int, int]]:
    """Character spans (start, end) of the person names in the text."""
```

- Text is one document: tokens joined by single spaces, one sentence per line.
- You may import `brpii.detect` and `brpii.lexicon` (the current detector, its regular
  expressions, name lexicons and helper functions), plus `collections itertools heapq math bisect
  functools operator re unicodedata typing dataclasses array string difflib`.
- Spans must lie inside the text, must not overlap, and may be at most 150 characters long.
- At most 120 s for the whole split.

## Score (higher is better)

F1 of
- **whole-name recall**: a name counts only if all of it is covered, since masking "Maria" and
  leaving "Aparecida da Silva" visible still leaks the person;
- **tight precision**: a finding counts if it overlaps a name and at most a quarter of its
  non-space characters fall outside person names, so one huge span cannot cover everything.

The feedback lists, per document, names, misses and wrong findings, and breaks errors down by
kind and shape ("missed: all caps, 2 words", "wrong: too wide, mixed case, 3+ words"). It never
quotes the text.

## Splits

- **dev** (scored here): LeNER-Br's dev and train sets, 62 documents and 3,670 names. brpii 0.1
  was tuned on these, so the baseline is already fitted to them.
- **holdout**: LeNER-Br's test set, 11 documents and 466 names. brpii 0.1 reported it three times
  without reading its errors; it decides whether an evolved candidate is accepted, once.
- A second corpus, UlyssesNER-Br (bills from the Chamber of Deputies), is never shown to the loop
  and only confirms the decision afterwards (`benchmarks/ulysses.py`).

## Results

| Round | Candidate | dev F1 | holdout F1 | UlyssesNER-Br | Decision |
|---|---|---|---|---|---|
| baseline | brpii 0.1 | 0.86895 | | | |
