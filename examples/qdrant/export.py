"""Convert saved, synthetic Qdrant Query Points responses into rankings."""
import argparse
import json
import sys
from pathlib import Path


def point_id(value):
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise ValueError("Point IDs must be unsigned integers or UUID strings")
    if isinstance(value, int):
        if value < 0:
            raise ValueError("Point IDs must be unsigned integers or UUID strings")
        return str(value)
    if not value.strip():
        raise ValueError("Point IDs must be unsigned integers or UUID strings")
    return value


def rankings(queries, responses):
    rows = []
    for row, query in enumerate(queries, 1):
        qid = query["id"]
        if qid not in responses:
            raise ValueError(f"No saved Qdrant response at row {row}")
        retrieved = []
        for point in responses[qid]["result"]["points"]:
            pid = point_id(point["id"])
            if pid in retrieved:
                raise ValueError(f"Duplicate point ID at row {row}")
            retrieved.append(pid)
        rows.append({"id": qid, "relevant": query["relevant"], "retrieved": retrieved})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("responses", type=Path)
    parser.add_argument("queries", type=Path)
    args = parser.parse_args()
    try:
        responses = json.loads(args.responses.read_text(encoding="utf-8"))
        queries = json.loads(args.queries.read_text(encoding="utf-8"))
        rows = rankings(queries, responses)
    except (OSError, UnicodeError, ValueError, KeyError, TypeError, AttributeError) as exc:
        parser.exit(2, f"Cannot convert saved responses: {exc}\n")
    json.dump(rows, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
