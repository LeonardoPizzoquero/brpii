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

- **dev** (scored here): LeNER-Br's dev and train sets, 60 documents and 1,835 names. brpii 0.1
  was tuned on these, so the baseline is already fitted to them.
- **holdout**: LeNER-Br's test set, 10 documents and 233 names. brpii 0.1 reported it three times
  without reading its errors; it decides whether an evolved candidate is accepted, once.
- A second corpus, UlyssesNER-Br (bills from the Chamber of Deputies), is never shown to the loop
  and only confirms the decision afterwards (`benchmarks/ulysses.py`).

## Results

**Round 1** (60 generations, 16 with Claude Opus 5.5 and 44 with Opus 5.6, effort high). The rule was
written before the holdout run: validate once the best dev candidate (ties go to the simpler one)
next to brpii 0.1; if it wins, rewrite it into the library using dev only, then confirm the rewrite
once on UlyssesNER-Br.

| | dev F1 | holdout F1 | holdout recall / tight precision | UlyssesNER-Br recall / precision | lines of rules |
|---|---|---|---|---|---|
| brpii 0.1 | 0.86895 | 0.83338 | 0.747 / 0.943 | 72.8% / 92.7% | 100 |
| evolved #61 | 0.96612 | **0.92768** | 0.906 / 0.951 | not measured | 2,107 with its word lists |
| **brpii 0.2** (rewrite) | **0.96695** | 0.92301 | 0.871 / 0.981 | **92.8% / 92.5%** | 560 |

- **Verdict: accepted**, and the rewrite is confirmed on the second corpus.
- Turning parts of #61 off one at a time showed that most of its functions change nothing measurable
  on dev. What pays: larger name lists, titles and labels before a name, places and things named
  after people, "SURNAME, Given names", and parts of a full name seen earlier in the text. Only those
  were rewritten, plus military ranks and the next form field after a name.
- *Data bug found in this round*: each LeNER-Br set also comes as one merged file, so the loop saw
  every document twice (62 "documents", 3,670 "names"). Every number above was computed again
  without it. With the duplicate, #61 scored 0.96568 on dev and 0.92869 on the holdout, and the
  verdict was the same.
- #61 is not kept in the repository: its comments quote people named in the documents.
