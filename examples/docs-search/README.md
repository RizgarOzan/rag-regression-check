# Check whether readers can find a Markdown page

Run a small search test on your own documentation before and after an edit.
This is a local SQLite FTS5 search engine. It cannot predict the results of
your hosted search provider. It reads Markdown under the chosen folder,
skips hidden paths and prints only IDs and relative file paths. Use a folder
containing only documentation you intend to index.

From the repository root, use Python 3.10+ with SQLite FTS5:

```bash
mkdir -p .rankings
python3 examples/docs-search/search.py examples examples/docs-search/queries.json > .rankings/baseline.json
# Edit a heading or a page, then run the search again.
python3 examples/docs-search/search.py examples examples/docs-search/queries.json > .rankings/candidate.json
python3 - <<'PY'
import json
from pathlib import Path
from check import compare

def read(name):
    return json.loads(Path(".rankings", name + ".json").read_text())

print(compare(read("baseline"), read("candidate"), 1))
PY
```

Replace `examples` with your docs directory and [queries.json](queries.json)
with a few real reader tasks. Each label needs a stable query ID, the
words a reader would type and one or more paths relative to that directory.
Use forward slashes. The example checks which page ranks first. A missing
labelled page is an error so a rename cannot silently change your test.

The script searches the first heading and the full Markdown source. A hit
in the heading gets extra weight. Set `--title-weight 1` to test equal
weights. It returns at most ten matches per question. The default tokenizer
does not segment all languages equally well. For a live engine, use its own
rankings instead. [Compare results on a PR](../pull-request).
