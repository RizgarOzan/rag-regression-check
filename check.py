"""Compare two ranked retrieval runs with binary relevance."""
import json
import math
import os
import sys
from pathlib import Path


def ids(values, location):
    if not isinstance(values, list) or not all(isinstance(x, str) and x.strip() for x in values):
        raise ValueError(f"{location}: Expected a list of nonempty string IDs")
    if len(set(values)) != len(values):
        raise ValueError(f"{location}: Duplicate document ID within a list")
    return set(values)


def index(rows, role):
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty JSON array")
    result = {}
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or not {"id", "relevant", "retrieved"} <= row.keys():
            raise ValueError(f"Row {i} needs id, relevant and retrieved")
        q = row["id"]
        if not isinstance(q, str) or not q.strip() or q in result:
            raise ValueError(f"Invalid or duplicate query ID at row {i}")
        location = f"{role} row {i}"
        gold = ids(row["relevant"], f"{location} relevant")
        if not gold:
            raise ValueError(f"{location} relevant: No relevant documents")
        ids(row["retrieved"], f"{location} retrieved")
        result[q] = (gold, row["retrieved"])
    return result


def score(gold, ranking, k):
    hits = [i for i, doc in enumerate(ranking[:k], 1) if doc in gold]
    ideal = sum(1 / math.log2(i + 1) for i in range(1, min(len(gold), k) + 1))
    dcg = sum(1 / math.log2(i + 1) for i in hits)
    return dcg / ideal, len(hits) / len(gold), 1 / hits[0] if hits else 0.0


def compare(base, candidate, k):
    if type(k) is not int or k < 1:
        raise ValueError("k must be a positive integer")
    a, b = index(base, "baseline"), index(candidate, "candidate")
    if a.keys() != b.keys():
        raise ValueError("Query IDs differ between runs")
    if any(a[q][0] != b[q][0] for q in a):
        raise ValueError("Relevant document IDs changed between runs")

    def averages(run):
        scores = (score(*run[q], k) for q in a)
        return [math.fsum(col) / len(a) for col in zip(*scores)]

    return dict(zip(("ndcg", "recall", "mrr"), zip(averages(a), averages(b))))


def read(name):
    try:
        return json.loads(Path(os.environ[name]).read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read {name.lower()} as UTF-8 JSON") from exc


def main():
    try:
        k = int(os.environ["CUTOFF"])
        limit = float(os.environ["LIMIT"])
    except ValueError as exc:
        raise ValueError("Expected numeric k and max-drop") from exc
    if not 0 <= limit <= 1:
        raise ValueError("max-drop must be between 0 and 1")
    base = read("BASELINE")
    scores = compare(base, read("CANDIDATE"), k)
    lines = [f"## Retrieval comparison ({len(base)} queries)", "",
             "| Metric | Baseline | Candidate | Change |",
             "|---|---:|---:|---:|"]
    failed = []
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf8") as out:
        for name, (old, new) in scores.items():
            delta = new - old
            if delta < -limit - 1e-12:
                failed.append(name)
            lines.append(f"| {name}@{k} | {old:.6f} | {new:.6f} | {delta:+.6f} |")
            print(f"{name}-delta={delta:.12f}", file=out)
        print(f"regressed={str(bool(failed)).lower()}", file=out)
    lines += ["", f"Allowed absolute drop per metric: {limit:g}.",
              "Exceeded by " + ", ".join(failed) + "." if failed else "All metrics within tolerance."]
    report = "\n".join(lines)
    print(report)
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf8") as summary:
        print(report, file=summary)
    return int(bool(failed))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ValueError as error:
        print(f"Invalid comparison: {error}", file=sys.stderr)
        sys.exit(2)
