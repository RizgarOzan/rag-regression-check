# Check a BEIR retrieval run

From the repository root, run this offline comparison with Python 3.10+.

```sh
python3 -m unittest -v test_beir
```

The synthetic baseline misses one query and returns a distractor first for
the other. The candidate finds both relevant papers for the first query and
the correct document for the second. Mean recall@2 rises from 0.25 to 1.0.

## Export your own results

Keep the same [BEIR qrels TSV](https://github.com/beir-cellar/beir/blob/ef83d29307061c65d04b035b4f4e7c18bd8374af/beir/util.py#L128-L131)
for both runs. Supply a [TREC run from util.save_runfile](https://github.com/beir-cellar/beir/blob/ef83d29307061c65d04b035b4f4e7c18bd8374af/beir/util.py#L134-L155)
or save your raw retrieval dictionary as JSON with
`json.dump(results, stream)` before evaluation. The JSON maps query IDs to
document IDs and scores, as in [candidate.json](candidate.json).
[util.save_results](https://github.com/beir-cellar/beir/blob/ef83d29307061c65d04b035b4f4e7c18bd8374af/beir/util.py#L158-L183)
writes aggregate metrics and loses the rankings.

```sh
mkdir -p .rankings
python3 examples/beir/export.py examples/beir/qrels.tsv examples/beir/baseline.run.trec --min-grade 1 > .rankings/base.json
python3 examples/beir/export.py examples/beir/qrels.tsv examples/beir/candidate.json --min-grade 1 > .rankings/new.json
```

Pass these files to the [action](../../README.md#add-the-check-to-a-pull-request)
as `baseline` and `candidate`, with `k: 2`. Use a different filename for the
output so the shell cannot truncate your input.

The converter ranks higher scores first and breaks ties by ascending document
ID. Missing queries get empty rankings. Extra queries fail the check. Choose
the same positive grade threshold for both runs. A query with no qualifying
document stops the export. The action scores binary relevance, so its nDCG
can differ from BEIR's graded evaluation. If a dataset excludes self-matches,
remove them from both runs before export.
