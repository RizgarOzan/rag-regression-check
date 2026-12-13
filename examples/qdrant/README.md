# Offline Qdrant export

From the repository root, with Python 3.10 or later:

```sh
python3 examples/qdrant/export.py examples/qdrant/responses.json examples/qdrant/queries.json > /tmp/qdrant-rankings.json
python3 -c 'import json; from check import compare; rows = json.load(open("/tmp/qdrant-rankings.json", encoding="utf-8")); print(compare(rows, rows, 2))'
python3 -m unittest -v test_qdrant_example
```

Everything runs offline with the standard library. No Qdrant server, API key
or client SDK is needed. These are invented point IDs and saved response shapes
from the [Query Points](https://api.qdrant.tech/api-reference/search/query-points)
endpoint, not a live search or real logs. The self-comparison checks that the
output meets `check.compare`'s input contract. For a regression check, export
baseline and candidate responses separately with the same query list.

`queries.json` is a separate relevance list: each query has an `id` and one or
more relevant point IDs. `responses.json` maps each query ID to its saved
response body. Include a response with `result.points: []` for a query with no
results; it stays in the output and scores zero. A missing query response is an
error.

The exporter keeps the order of `result.points`. Qdrant point IDs are unsigned
integers or UUIDs. Integer IDs become strings, so `0` becomes `"0"`, and UUID
strings are kept exactly as returned. Write relevant IDs in `queries.json` the
same way. Scores, vectors and payloads are not needed. No scoring code is
changed.
