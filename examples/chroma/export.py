"""Convert one Chroma query batch into ranked rows without exposing query text."""
import argparse
import json
from pathlib import Path


def rankings(queries, result):
    if not isinstance(queries, list) or not queries:
        raise ValueError("Expected a nonempty list of query labels")
    batches = result.get("ids") if isinstance(result, dict) else None
    if not isinstance(batches, list) or len(batches) != len(queries):
        raise ValueError("Expected one ids list per query, including empty results")

    seen = set()
    rows = []
    for n, (query, hits) in enumerate(zip(queries, batches), 1):
        if not isinstance(query, dict):
            raise ValueError(f"Expected a query object at row {n}")
        qid = query.get("id")
        if not isinstance(qid, str) or not qid.strip() or qid in seen:
            raise ValueError(f"Invalid or duplicate query ID at row {n}")
        seen.add(qid)
        gold = query.get("relevant")
        if not gold:
            raise ValueError(f"No relevant record IDs at row {n}")
        for field, values in (("relevant", gold), ("ids", hits)):
            if not isinstance(values, list) or not all(isinstance(v, str) and v.strip() for v in values):
                raise ValueError(f"Expected a list of nonempty strings for {field} at row {n}")
            if len(set(values)) != len(values):
                raise ValueError(f"Duplicate record ID in {field} at row {n}")
        rows.append({"id": qid, "relevant": gold, "retrieved": hits})
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("queries", type=Path)
    parser.add_argument("result", type=Path)
    args = parser.parse_args()
    try:
        labels = json.loads(args.queries.read_text(encoding="utf-8-sig"))
        batch = json.loads(args.result.read_text(encoding="utf-8-sig"))
        print(json.dumps(rankings(labels, batch), indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Cannot convert Chroma query batch: {exc}\n")
