"""Convert one CSV of labelled, ranked search results into two action inputs."""
import argparse
import csv
import json
from pathlib import Path


def convert(path):
    by_query = {}
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames != ["query_id", "document_id", "relevant", "baseline_rank", "candidate_rank"]:
            raise ValueError("Expected the header in search.csv")
        for row in reader:
            q, doc = row["query_id"], row["document_id"]
            if None in row or None in row.values() or not q.strip() or not doc.strip():
                raise ValueError(f"Malformed CSV row {reader.line_num}")
            group = by_query.setdefault(q, {})
            if doc in group or row["relevant"] not in ("0", "1"):
                raise ValueError(f"Duplicate document or invalid label at row {reader.line_num}")
            group[doc] = row
    if not by_query:
        raise ValueError("No labelled queries")

    def run(field):
        rows = []
        for q, group in by_query.items():
            gold = [doc for doc, row in group.items() if row["relevant"] == "1"]
            hits = sorted((int(row[field]), doc) for doc, row in group.items() if row[field])
            if not gold or any(pos != i for i, (pos, _) in enumerate(hits, 1)):
                raise ValueError(f"Check labels and contiguous one-based ranks in {field}")
            rows.append({"id": q, "relevant": gold, "retrieved": [doc for _, doc in hits]})
        return rows
    return run("baseline_rank"), run("candidate_rank")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    before, after = convert(args.csv)
    args.output.mkdir(exist_ok=True, parents=True)
    for name, rows in (("baseline", before), ("candidate", after)):
        (args.output / f"{name}.json").write_text(json.dumps(rows, indent=2), encoding="utf8")
