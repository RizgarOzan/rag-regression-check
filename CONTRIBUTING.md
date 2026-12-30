# Contributing

RAG Regression Check is a small, dependency-free comparator for ranked document
IDs. Bug fixes, additional retriever adapters, and examples that demonstrate a
real ranking change are welcome.

## Run locally

Use Python 3.10 or newer. No API key, database, or model is required for the
core tests.

```sh
git clone https://github.com/RizgarOzan/rag-regression-check.git
cd rag-regression-check
python -m unittest -v
python report.py examples/baseline.json examples/candidate.json --k 2 --output /tmp/retrieval-report.html
```

For a failing comparison, reverse the fixture paths. Exit 1 means regression,
not a failed report generation. Open the output in a browser to inspect it.

## Make a useful change

- Choose an existing [starter issue](https://github.com/RizgarOzan/rag-regression-check/labels/good%20first%20issue)
  or open an issue with the concrete problem and a small reproducible fixture.
- Preserve the input contract: one unique query ID, unique relevant and retrieved
  document IDs, the same queries and ground truth in both runs.
- Add tests for edge cases, especially empty retrieval, ties, reordered queries,
  non-ASCII IDs and threshold boundaries. Reuse the core scoring implementation.
- For a new adapter, use a saved fixture that runs without a live service;
  document how to produce equivalent real results.
- If you change the offline report, regenerate its checked-in HTML using the
  command in the README. Refresh the browser screenshot if layout changes.
- Describe exactly what you tested, any untested behavior, and any AI assistance
  used. Keep pull requests scoped so reviewers can reproduce them.

Do not include private data, API keys, or unlicensed datasets. By submitting
your changes, you agree to license your contribution under the repository's
[MIT license](LICENSE).
