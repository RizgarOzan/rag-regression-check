"""Convert BEIR judgments and a saved retrieval run to ranked document IDs."""
import argparse
import csv
import json
import math
from pathlib import Path


def load_scores(path):
    with path.open(encoding="utf-8-sig") as stream:
        if path.suffix.lower() == ".json":
            return json.load(stream)
        scores = {}
        for line in stream:
            query, _, doc, _, score, _ = line.split()
            hits = scores.setdefault(query, {})
            if doc in hits:
                raise ValueError("Duplicate document in a TREC query")
            hits[doc] = float(score)
        return scores


def rankings(qrels, scores, min_grade=1):
    if min_grade < 1:
        raise ValueError("Minimum grade must be positive")
    gold = {}
    with qrels.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, delimiter="\t")
        if next(reader, None) != ["query-id", "corpus-id", "score"]:
            raise ValueError("Expected a BEIR qrels TSV header")
        for query, doc, grade in reader:
            labels = gold.setdefault(query, {})
            if not query.strip() or not doc.strip() or doc in labels:
                raise ValueError(f"Empty ID or duplicate judgment at line {reader.line_num}")
            labels[doc] = int(grade)
    if not gold or not isinstance(scores, dict) or scores.keys() - gold.keys():
        raise ValueError("Check the split and supply document scores, not summary metrics")

    rows = []
    for query, labels in gold.items():
        relevant = [doc for doc, grade in labels.items() if grade >= min_grade]
        if not relevant:
            raise ValueError("A query has no relevant document at this grade cutoff")
        hits = scores.get(query, {})
        if not isinstance(hits, dict) or any(
            not doc.strip() or type(value) not in (int, float) or not math.isfinite(value)
            for doc, value in hits.items()
        ):
            raise ValueError("Expected document IDs mapped to finite numeric scores")
        ranked = sorted(hits, key=lambda doc: (-hits[doc], doc))
        rows.append({"id": query, "relevant": relevant, "retrieved": ranked})
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("qrels", type=Path)
    parser.add_argument("run", type=Path)
    parser.add_argument("--min-grade", type=int, default=1)
    args = parser.parse_args()
    try:
        rows = rankings(args.qrels, load_scores(args.run), args.min_grade)
    except (ValueError, OSError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(rows, indent=2))
