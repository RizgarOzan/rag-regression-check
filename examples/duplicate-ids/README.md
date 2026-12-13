# When the text ties but the IDs disagree

A retrieval test can flag a regression even when readers see the same text.
This example isolates that effect on [NanoArguAnaRetrieval](https://huggingface.co/datasets/mteb/NanoArguAnaRetrieval/tree/63ac9f026e8f6b85dc0622f3d630ed7a1758e9ec)
(train split, CC BY 4.0). Credit goes to [lxer19 for the duplicate audit](https://github.com/embeddings-benchmark/mteb/pull/4959)
and [manjast for the rank-one replay](https://github.com/embeddings-benchmark/mteb/issues/6241).
I reproduced the replay and tested how much the distinction matters in a
SQLite FTS5 search. I used the original labels throughout the search.

## A search with two tie policies

I indexed 3,635 documents and ran 50 queries twice. Both runs use SQLite
BM25 and the same terms, joined with OR. Both break ties by title and
body. The only change is the final ordering of IDs for exact copies,
ascending or descending. This leaves the sequence of title and body pairs
unchanged.

| ID order | nDCG@10 | Recall@10 | MRR@10 |
|---|---:|---:|---:|
| Ascending | 0.359895 | 0.640000 | 0.269222 |
| Descending | 0.359282 | 0.640000 | 0.268556 |

Six top-ten ID lists changed. Three labelled documents changed rank.
Two moved down one position and one moved up. This small effect is specific
to this ranking, tokenizer and dataset. Different IDs can still matter for
provenance or access rights, so the check keeps exact ID matching.

## A controlled replay

The corpus contains 25 pairs with identical titles and bodies. Five
queries label one member of a pair. Start each query with its labelled
document at rank one, then replace it with the other copy when available.
No model runs in this experiment.

| Run | nDCG@10 |
|---|---:|
| All labelled IDs | 1.00 |
| Swap the first affected ID | 0.98 |
| Swap all five | 0.90 |
| Map both labels and hits to one representative per exact pair | 1.00 |

The last row is a diagnostic control. It changes the evaluation labels.
Do not compare that row with a leaderboard or silently deduplicate your
production results. This replay assumes one positive per query.

## Reproduce

From the repository root, use Python with PyArrow and SQLite FTS5.
I used Python 3.12.14, PyArrow 26.0.0 and SQLite 3.53.1. The optional fetch
step downloads three public Parquet files (about 2.2 MB in total), verifies
their SHA-256 digests and keeps them under the ignored .rankings directory.
The action itself uses no PyArrow dependency.

```bash
python3 examples/duplicate-ids/fetch.py
python3 examples/duplicate-ids/replay.py .rankings/nano/data .rankings/nano
python3 examples/duplicate-ids/search.py .rankings/nano/data .rankings/nano
python3 - <<'PY'
import json
from pathlib import Path
from check import compare

def read(name):
    return json.loads(Path(".rankings/nano", name + ".json").read_text())

for left, right in [("base", "one"), ("base", "swapped"),
                    ("canonical", "control"), ("asc", "desc")]:
    print(left, right, compare(read(left), read(right), 10))
PY
```

To run only the synthetic tests without downloading anything, use
`python3 -m unittest -v test_duplicate_ids`. For a [pull request check](../pull-request),
use asc.json and desc.json as the inputs with k set to 10. Zero tolerance
flags the difference. An absolute tolerance of 0.001 lets this example pass.
