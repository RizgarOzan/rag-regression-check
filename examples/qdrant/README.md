# Offline Qdrant Query Points export

From the repository root, with Python 3.10 or later:

```sh
python3 examples/qdrant/export.py examples/qdrant/responses.json examples/qdrant/queries.json > /tmp/qdrant-rankings.json
python3 -c 'import json; from check import compare; rows = json.load(open("/tmp/qdrant-rankings.json", encoding="utf-8")); print(compare(rows, rows, 2))'
python3 -m unittest -v test_qdrant_example
```

Everything runs offline with the Python standard library and invented data.
No Qdrant server, credentials, or client SDK are required.

`queries.json` lists labelled queries with their expected document IDs as
strings. `responses.json` maps each query ID to a saved Qdrant Query Points
response (`result.points`). Point IDs are converted to strings in order so
integer IDs (including `0`) and UUID strings are preserved as strings, repeated
point IDs keep their first rank, and queries with empty `points` stay in the
output. A missing response for a labelled query raises an error.
