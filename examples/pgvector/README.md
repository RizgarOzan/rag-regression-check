# Offline PostgreSQL / pgvector export

Compare two synthetic search results from the repository root (Python 3.10+):

```sh
python examples/pgvector/export.py examples/pgvector/baseline.json examples/pgvector/queries.json > /tmp/pgvector-before.json
python examples/pgvector/export.py examples/pgvector/candidate.json examples/pgvector/queries.json > /tmp/pgvector-after.json
python report.py /tmp/pgvector-before.json /tmp/pgvector-after.json --k 1 --output /tmp/pgvector-report.html
```

The report command exits 1 for the deliberately regressed candidate: at rank 1,
`query-tie` loses its relevant document. The other successful query stays the
same and `query-empty` has no hits in either run. A baseline self-comparison
exits 0. All IDs, distances and relevance labels are invented, not a live
pgvector benchmark. No PostgreSQL instance, extension or client package is
required to run the example.

## Export shape

`queries.json` is the complete list of query IDs and nonempty, unique relevant
document ID lists. Results are a flat array of rows with `query_id`,
`document_id`, and finite numeric `distance`; IDs are nonempty strings (cast
numeric database IDs to text). Unknown query IDs or malformed rows cause
exit 2, not silently skipped data. A query with no result rows remains in the
output with an empty `retrieved` list; only omit rows for a genuinely completed
search with no hits, not a failed or missing search.

The converter assumes a lower distance ranks first (for example cosine
distance, `<=>`). It sorts ascending by distance and breaks exact ties by
lexicographic document ID, keeping only the closest occurrence of each
document even if several chunks were exported. It does not recompute distances,
expand the result window, or change the core scoring metrics.

## Equivalent rows from a real project

For example, with a table `document_chunks(document_id, chunk_id, embedding)`
and a cosine-distance search, run a parameterized query for each query ID,
vector and chunk limit. This uses PostgreSQL positional placeholders; adapt
binding syntax to your client. Store the rows as a JSON array in the same format
as the fixtures, combining the completed queries. Keep the same search window
and relevance list for both runs.

```sql
SELECT $1::text AS query_id,
       document_id::text AS document_id,
       embedding <=> $2::vector AS distance
FROM document_chunks
WHERE embedding IS NOT NULL
ORDER BY distance, document_id::text COLLATE "C", chunk_id
LIMIT $3;
```

If duplicate chunks fill the raw result window, decide on sufficient retrieval
headroom or aggregate per-document before exporting; this example cannot
recover documents that were never returned. The SQL is illustrative and not
executed by these offline tests.

Run `python -m unittest -v test_pgvector_example` to verify the export and
ranking contract.
