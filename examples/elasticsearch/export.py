"""Convert saved, synthetic Elasticsearch responses into document rankings."""
import argparse
import json
import sys
from pathlib import Path
from typing import TypedDict


class Query(TypedDict):
    id: str
    relevant: list[str]


class Source(TypedDict, total=False):
    document_id: str


class OptionalHitFields(TypedDict, total=False):
    _source: Source


class Hit(OptionalHitFields, total=False):
    _id: str


class Hits(TypedDict):
    hits: list[Hit]


class SearchResponse(TypedDict):
    hits: Hits


class Ranking(Query):
    retrieved: list[str]


def rankings(queries: list[Query], responses: dict[str, SearchResponse]) -> list[Ranking]:
    rows: list[Ranking] = []
    for query in queries:
        retrieved: list[str] = []
        seen: set[str] = set()
        for hit in responses[query["id"]]["hits"]["hits"]:
            source = hit.get("_source", {})
            document_id = source["document_id"] if "document_id" in source else hit["_id"]
            if not isinstance(document_id, str) or not document_id.strip():
                raise ValueError("Document IDs must be nonempty strings")
            if document_id not in seen:
                seen.add(document_id)
                retrieved.append(document_id)
        rows.append({"id": query["id"], "relevant": query["relevant"], "retrieved": retrieved})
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
