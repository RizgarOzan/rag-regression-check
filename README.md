# RAG Regression Check

[![Tests](https://github.com/RizgarOzan/rag-regression-check/actions/workflows/test.yml/badge.svg)](https://github.com/RizgarOzan/rag-regression-check/actions/workflows/test.yml)

Did a change to your search index push the right document off the first page?
Compare two ranked result files in GitHub Actions. The check fails if nDCG,
recall or mean reciprocal rank drops more than you allow.

Bring results from any retriever. The action compares IDs, so it works across
languages without tokenizing text. It runs locally on the runner with the
Python standard library. It needs no API key, model or network call to score.

**Start with your data.** [Qdrant](examples/qdrant) · [Chroma](examples/chroma) · [BEIR / TREC](examples/beir) · [ranx](examples/ranx) · [Haystack and LlamaIndex](examples/frameworks) · [CSV](examples/csv)

| Try a change | What you can see |
|---|---|
| [Which regressions are ID ties?](examples/duplicate-ids) | Run 50 NanoArguAna queries twice. Identical text can change nDCG when the tie order changes. |
| [Use it on every PR](https://github.com/RizgarOzan/rag-regression-check/tree/main/examples/pull-request) | Generate fresh results and compare them with the baseline from the PR base. |
| [Check your documentation](examples/docs-search) | Index a Markdown folder locally and see whether readers can find the right page after an edit. |
| [Compare two CSV rankings](examples/csv) | Score a spreadsheet of labelled search results without running a database. |
| [Elasticsearch](https://github.com/RizgarOzan/rag-regression-check/tree/main/examples/elasticsearch) | Turn saved hits into ranked document IDs. Try a repeated chunk and an empty result without a running cluster. |
| [pgvector](examples/pgvector) | Convert saved distance rows into deterministic rankings, including repeated chunks and queries with no hits. |
| [SQLite FTS5](https://github.com/RizgarOzan/rag-regression-check/tree/main/examples/sqlite) · [CI runs](https://github.com/RizgarOzan/rag-regression-check/actions/workflows/sqlite.yml) | Boost title matches in a small help centre. The refund policy moves ahead of a shipping article. |
| [One-file demo](#try-it) | Push one hit below the cutoff and watch the check fail. |
| [Turkish BM25](#check-a-real-search-change) | Remove stemming across 58 queries and measure the loss in recall. |

<details>
<summary>Preview the job summary for the failing demo</summary>

| Metric | Baseline | Candidate | Change |
|---|---:|---:|---:|
| ndcg@2 | 0.748026 | 0.666667 | -0.081359 |
| recall@2 | 0.833333 | 0.666667 | -0.166667 |
| mrr@2 | 0.833333 | 0.666667 | -0.166667 |

The allowed drop is 0.01. All three metrics cross it, so the step fails.

</details>

## Inspect a regression offline

Generate a single HTML report with the same metric values and failure threshold
as the action, plus the per-query nDCG deltas and first-hit ranks. It contains
no external scripts or network dependencies.

[![Offline report showing a deliberately reversed example and three failing metrics](examples/visual-report/screenshot.png)](examples/visual-report/report.html)

```bash
python report.py examples/candidate.json examples/baseline.json --k 2 --max-drop 0.01 --output report.html
```

Open `report.html` locally (or [download the generated example](examples/visual-report/report.html)).
This command intentionally returns exit code 1: the existing illustrative
fixtures are reversed to simulate a regression. Swap the filenames for a passing
comparison. Invalid inputs return 2. The CLI reports aggregate scores (macro
averaged) and sorts query rows by descending severity. Keep the generated HTML
private if your inputs contain sensitive query IDs.

The core score and GitHub Action remain unchanged. [Contributing guide](CONTRIBUTING.md) · [Starter issues](https://github.com/RizgarOzan/rag-regression-check/labels/good%20first%20issue).

## Try it

[Marketplace](https://github.com/marketplace/actions/rag-regression-check) · [See a passing run](https://github.com/RizgarOzan/rag-regression-check/actions/runs/49139527747)

**Try one file in your own repository.** Copy [try.yml](https://github.com/RizgarOzan/rag-regression-check/blob/main/.github/workflows/try.yml)
to `.github/workflows/try.yml` on your default branch. Open **Actions → Try retrieval scoring → Run workflow**.
The workflow creates its own inputs. It needs no checkout or credentials.
Leave the box clear for a passing run, then select **simulate_drop** to move
one relevant document to third place. At a cutoff of two, nDCG falls from
0.748 to 0.667 and the check fails.

### Install with your AI agent

Paste this into Claude Code, Codex, Cursor or any agent with a shell:

```text
Add a search regression check to this repository with https://github.com/RizgarOzan/rag-regression-check
1. Read its README and copy .github/workflows/try.yml from it into .github/workflows/ here.
2. Find where this project produces ranked search results and show me which example in the README fits.
3. Show me the diff before you commit anything.
```

## Check a real search change

In [Turkish RAG Eval](https://github.com/RizgarOzan/turkish-rag-eval/actions/runs/49148177210),
I use this action to check a BM25 implementation on 58 labelled questions.
The [exporter](https://github.com/RizgarOzan/turkish-rag-eval/blob/8c4ee24/docs/export_rankings.py)
keeps the first five distinct articles in each ranking. The
[workflow](https://github.com/RizgarOzan/turkish-rag-eval/blob/f7bee16/.github/workflows/article-retrieval.yml)
runs both revisions against the same data when retrieval code changes.
[Push runs](https://github.com/RizgarOzan/turkish-rag-eval/actions/runs/49151225018)
use the previous code. [Manual runs](https://github.com/RizgarOzan/turkish-rag-eval/actions/runs/49151227842)
use a saved reference.

| Tokenization | Correct article in top 5 | nDCG@5 | MRR@5 |
|---|---:|---:|---:|
| First five characters of each token | 55/58 | 0.8645 | 0.8368 |
| Whole tokens | 50/58 | 0.7409 | 0.6997 |

To reproduce this comparison from a checkout of
[the benchmark](https://github.com/RizgarOzan/turkish-rag-eval/tree/8c4ee24),
install it with `python -m pip install -e .` and run the commands below from
its root. Both runs use the same questions and corpus. The article check
measures whether the right document turns up, even if the returned passage
doesn't contain the answer.

```bash
python docs/export_rankings.py > baseline.json
python -c "import json; from docs.export_rankings import rankings; print(json.dumps(rankings(None)))" > candidate.json
```

## Add the check to a pull request

[Copy the workflow](https://github.com/RizgarOzan/rag-regression-check/blob/main/examples/pull-request/retrieval.yml)
and follow the [setup guide](https://github.com/RizgarOzan/rag-regression-check/tree/main/examples/pull-request).
It expects a reference file on your default branch and an exporter that runs
your current search code. If you already produce both files, add this step
after the export in your existing job:

```yaml
- uses: RizgarOzan/rag-regression-check@v1
  id: retrieval
  with:
    baseline: baseline.json
    candidate: candidate.json
    k: 5
    max-drop: '0.01'
```

Keep the corpus, query set and relevance labels fixed across both runs.
If you split documents into chunks, map them back to stable document IDs
and keep the first occurrence.

The [offline Elasticsearch example](examples/elasticsearch/README.md) exports
saved document or chunk hits with a separate relevance list, using only the
Python standard library.

## Input format

Each UTF-8 JSON file holds a nonempty array. For example:

```json
[
  {"id":"東京","relevant":["地下鉄"],"retrieved":["バス","地下鉄"]},
  {"id":"İstanbul","relevant":["metro","tramvay"],"retrieved":[]}
]
```

Use unique, nonempty strings for IDs. Each query needs at least one relevant
document. List retrieved IDs best first, with no duplicates. An empty ranking
scores zero. Both files must contain the same query IDs and relevance sets.
Row order can differ. IDs match exactly, including case and Unicode spelling.
You can use opaque IDs to keep query text out of the files.

## Scoring and outputs

Each query has equal weight. At the first `k` positions (default 10), recall
counts the fraction of all relevant IDs found. MRR averages the reciprocal
rank of the first hit. nDCG uses binary relevance, a 1/log2(rank + 1)
discount and the ideal ranking for each query. These scores measure retrieval.
They cannot tell whether a generated answer is correct.

`max-drop` defaults to 0. A value of 0.01 allows one percentage point of
absolute loss on each metric. The check compares unrounded scores with a
1e-12 floating point tolerance. It reports `ndcg-delta`, `recall-delta`,
`mrr-delta` (candidate minus baseline) and `regressed` (true or false).
Invalid input fails the step before it reports scores.

### Find regressions hidden by the average

Add `show-regressions: 'true'` under `with` to see up to five queries with
the largest nDCG drops. Suppose each of two queries has one relevant result.
One moves from second to first and the other from first to second.
The average stays flat. At `k: 2`, the summary shows the second query.

| Baseline row | First hit before | First hit after | nDCG change |
|---:|---:|---:|---:|
| 2 | 1 | 2 | -0.369070 |

With multiple relevant results, nDCG can fall even if the first hit stays put.
Rows start at 1 in the baseline JSON array. Ties follow baseline order.
`no hit` means no relevant result appeared in the top `k`. The table omits
query and document IDs. It is off by default and leaves the aggregate
pass/fail rule unchanged.

## Contribute

[Find an open first issue](https://github.com/RizgarOzan/rag-regression-check/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22good%20first%20issue%22).
Each task includes a test case. Check for an existing pull request before
starting so two people don't spend time on the same fix.

[Report a problem with a minimal example](https://github.com/RizgarOzan/rag-regression-check/issues/new?template=reproduce.yml)
or adapt the [SQLite exporter](examples/sqlite/export.py) for a different engine.
You can reproduce a report locally with the [Python example](examples/sqlite).

For a small first contribution, see how [rishav-raj-genx added Elasticsearch support](https://github.com/RizgarOzan/rag-regression-check/pull/3)
with saved responses and five tests.

Run `python3 -m unittest -v` from the checkout before submitting a change.

For other search engines, send a small export example.
Include the engine version, a synthetic query and the expected ranking.
Keep private search logs out of issues and pull requests.

Tested on Ubuntu. The composite action needs Bash and Python 3.10+.
[MIT license](https://github.com/RizgarOzan/rag-regression-check/blob/v1.0.0/LICENSE).
