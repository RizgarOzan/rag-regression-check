"""Convert synthetic saved pgvector result rows to ranked document IDs."""
import argparse
import json
import math
import sys
from pathlib import Path


def valid_id(value):
    return isinstance(value, str) and bool(value.strip())


def rankings(queries, results):
    if not isinstance(queries, list) or not queries:
        raise ValueError("Expected a nonempty query array")
    if not isinstance(results, list):
        raise ValueError("Expected a result row array")
    by_query = {}
    gold = {}
    for number, query in enumerate(queries, 1):
        if not isinstance(query, dict) or not valid_id(query.get("id")):
            raise ValueError(f"Query row {number}: invalid query ID")
        qid = query["id"]
        relevant = query.get("relevant")
        if qid in gold:
            raise ValueError(f"Query row {number}: duplicate query ID")
        if (not isinstance(relevant, list) or not relevant
                or not all(valid_id(doc) for doc in relevant)
                or len(set(relevant)) != len(relevant)):
            raise ValueError(f"Query row {number}: expected unique nonempty relevant IDs")
        gold[qid] = relevant
        by_query[qid] = []
    for number, row in enumerate(results, 1):
        if not isinstance(row, dict):
            raise ValueError(f"Result row {number}: expected an object")
        qid, doc, distance = row.get("query_id"), row.get("document_id"), row.get("distance")
        if not valid_id(qid) or qid not in by_query:
            raise ValueError(f"Result row {number}: unknown or invalid query ID")
        if not valid_id(doc):
            raise ValueError(f"Result row {number}: invalid document ID")
        try:
            finite = type(distance) in (int, float) and math.isfinite(distance)
        except OverflowError:
            finite = False
        if not finite:
            raise ValueError(f"Result row {number}: distance must be a finite number")
        by_query[qid].append((distance, doc))
    return [{"id": qid, "relevant": relevant,
             "retrieved": list(dict.fromkeys(doc for _, doc in sorted(by_query[qid])))}
            for qid, relevant in gold.items()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("queries", type=Path)
    args = parser.parse_args()
    try:
        results = json.loads(args.results.read_text(encoding="utf-8"))
        queries = json.loads(args.queries.read_text(encoding="utf-8"))
        rows = rankings(queries, results)
    except (OSError, UnicodeError, json.JSONDecodeError):
        parser.exit(2, "Cannot convert saved rows: expected readable UTF-8 JSON inputs\n")
    except ValueError as exc:
        parser.exit(2, f"Cannot convert saved rows: {exc}\n")
    json.dump(rows, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
