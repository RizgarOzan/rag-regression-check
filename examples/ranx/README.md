# Check saved ranx rankings on pull requests

Compare two [ranx](https://github.com/AmenRa/ranx) runs without installing
ranx on the GitHub runner. The workflow reads saved rankings, so you can
run the retrieval step locally.

1. Copy [ranx.yml](ranx.yml) to `.github/workflows/ranx.yml` in your repository.
2. Copy [ranx-results](ranx-results) to the root of your repository.
3. Open a pull request that adds those files. Look for **Check ranx rankings**
   in the checks tab. To see a failure, swap the contents of
   `ranx-results/baseline.trec` and `ranx-results/candidate.trec`.

To use your own experiment, save the same judgments and both rankings from
your existing ranx script. Use a single word for each run’s `name` field.

```python
from pathlib import Path

Path("ranx-results").mkdir(exist_ok=True)
baseline.name = "baseline"
candidate.name = "candidate"
qrels.save("ranx-results/qrels.trec")
baseline.save("ranx-results/baseline.trec")
candidate.save("ranx-results/candidate.trec")
```

Review the query and document IDs before committing those files. Use synthetic
or public data in a public repository. Keep the baseline fixed while testing
a change. The job runs when a pull request changes a TREC file or this workflow.
You can also start it manually.

The sample corrects the first query and keeps the second one correct.
Both ranx and the action report recall@1 rising from 0.5 to 1.0. The job checks
binary nDCG, recall and MRR at rank 1. Any drop in any of the three metrics fails the check by default.
In `ranx.yml`, set `k` to the depth your app displays.
Graded relevance and tied scores can produce different results across tools.
