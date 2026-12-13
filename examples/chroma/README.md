# Compare Chroma search results

An empty result can vanish from a score if the exporter skips the query.
Here the shipping query returns nothing in the baseline and finds the right
record in the candidate. Both runs still score all three queries.

## Try the saved responses

From the repository root, use Python 3.10+ to export the synthetic batches.
No database, model or Chroma installation is needed.

```bash
python3 examples/chroma/export.py examples/chroma/queries.json examples/chroma/baseline.json > baseline.json
python3 examples/chroma/export.py examples/chroma/queries.json examples/chroma/candidate.json > candidate.json
python3 -m unittest -v test_chroma
```

Pass the two generated files to the [action](../../README.md#add-the-check-to-a-pull-request).
At `k: 1`, recall improves from 1/3 to 3/3. At `k: 2`, MRR goes from 0.5 to 1.

## Use a collection

Chroma's [query API](https://docs.trychroma.com/docs/querying-collections/query-and-get)
returns [one list of record IDs per input](https://github.com/chroma-core/chroma/blob/de23e66316caa9edbc571427c9d9e617a8abf458/chromadb/api/types.py#L619-L637).
If your existing collection has a text embedding function, run this in your
evaluation script from the checkout. Supply a local dictionary named
`text_by_id` and labels for your own record IDs.

```python
import json
from pathlib import Path
from examples.chroma.export import rankings

labels = json.loads(Path("examples/chroma/queries.json").read_text(encoding="utf8"))
texts = [text_by_id[q["id"]] for q in labels]
result = collection.query(query_texts=texts, n_results=5, include=[])
rows = rankings(labels, result)
Path("candidate.json").write_text(json.dumps(rows), encoding="utf8")
```

Keep the query order identical to the label order. Chroma does not return
your query IDs, so a reordered batch of the same length cannot be detected.
Use an empty list for a query with no hits. The exporter rejects missing
batches and flat IDs from `collection.get()`. It uses record IDs as supplied.
For a chunk index, label chunks or map hits to stable document IDs first.
