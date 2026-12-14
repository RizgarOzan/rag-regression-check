"""Convert saved, synthetic Qdrant Query Points responses into document rankings."""
import argparse
import json
import sys
from pathlib import Path
from typing import TypedDict, Union


PointId = Union[int, str]


class Query(TypedDict):
    id: str
    relevant: list[str]


class ScoredPoint(TypedDict):
    id: PointId


class QueryPointsResult(TypedDict):
    points: list[ScoredPoint]


class QueryPointsResponse(TypedDict):
    result: QueryPointsResult


class Ranking(Query):
    retrieved: list[str]


def _point_id_to_str(point_id: object) -> str:
    if isinstance(point_id, bool):
        raise ValueError("Point IDs must be integer or nonempty string values")
    if isinstance(point_id, int):
        return str(point_id)
    if isinstance(point_id, str) and point_id.strip():
        return point_id
    raise ValueError("Point IDs must be integer or nonempty string values")


def rankings(queries: list[Query], responses: dict[str, QueryPointsResponse]) -> list[Ranking]:
    rows: list[Ranking] = []
    for query in queries:
        query_id = query["id"]
        if query_id not in responses:
            raise KeyError(f"Missing Qdrant response for query {query_id!r}")
        retrieved: list[str] = []
        seen: set[str] = set()
        for point in responses[query_id]["result"]["points"]:
            doc_id = _point_id_to_str(point["id"])
            if doc_id not in seen:
                seen.add(doc_id)
                retrieved.append(doc_id)
        rows.append({"id": query_id, "relevant": query["relevant"], "retrieved": retrieved})
    return rows


def main() -> int:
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
