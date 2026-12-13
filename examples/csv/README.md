# Check two ranked search exports in a spreadsheet

Start with [search.csv](search.csv). Each row represents one query and
one document. Include every known relevant document even when both searches
miss it. Label it 1 for relevant or 0 for irrelevant. Ranks start at 1
and have no gaps. Leave a cell blank if that run missed the document.

From the repository root, with Python 3.10+:

```bash
python3 examples/csv/export.py examples/csv/search.csv .rankings/csv
python3 - <<'PY'
import json
from pathlib import Path
from check import compare

def read(name):
    return json.loads(Path(".rankings/csv", name + ".json").read_text())

print(compare(read("baseline"), read("candidate"), 1))
PY
```

The two invented queries move from zero to two first-place matches.
Change the ranks to try your own results. Save the CSV as UTF-8 with
commas and treat IDs as text to preserve leading zeroes. The exporter
writes baseline.json and candidate.json in the chosen output directory.
Use a fresh output directory if you want to keep an earlier run.

For recurring checks, generate both rankings from your search service
instead of editing the spreadsheet. Use the same query labels and pass
the exported files to [the action](../../README.md#add-the-check-to-a-pull-request).
