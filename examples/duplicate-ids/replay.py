"""Measure score sensitivity to an exact copy at rank one, not model quality."""
import argparse
from collections import defaultdict
import json
from pathlib import Path


def replay(corpus, judgments):
    groups = defaultdict(list)
    keys = {}
    for row in corpus:
        doc = row["_id"]
        if doc in keys:
            raise ValueError("Repeated corpus ID")
        key = row["title"], row["text"]
        keys[doc] = key
        groups[key].append(doc)

    baseline, swapped, canonical, control = [], [], [], []
    seen = set()
    for row in judgments:
        query, doc = row["query-id"], row["corpus-id"]
        if query in seen or row["score"] != 1 or doc not in keys:
            raise ValueError("Expected one known positive document per query")
        seen.add(query)
        copies = sorted(groups[keys[doc]])
        other = next((copy for copy in copies if copy != doc), doc)
        item = {"id": query, "relevant": [doc], "retrieved": [doc]}
        baseline.append(item)
        swapped.append(dict(item, retrieved=[other]))
        # Canonicalize both sides only in this diagnostic control.
        representative = copies[0]
        canonical.append(dict(item, relevant=[representative], retrieved=[representative]))
        control.append(dict(item, relevant=[representative],
                            retrieved=[min(groups[keys[other]])]))
    return baseline, swapped, canonical, control


def main():
    import pyarrow.parquet as pq

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    runs = replay(pq.read_table(args.data / "corpus.parquet").to_pylist(),
                  pq.read_table(args.data / "qrels.parquet").to_pylist())
    base, swapped, canonical, control = runs
    one = base.copy()
    changed = [i for i, (a, b) in enumerate(zip(base, swapped)) if a != b]
    if changed:
        one[changed[0]] = swapped[changed[0]]
    args.out.mkdir(exist_ok=True, parents=True)
    for name, rows in (("base", base), ("one", one), ("swapped", swapped),
                       ("canonical", canonical), ("control", control)):
        (args.out / f"{name}.json").write_text(json.dumps(rows, indent=2), encoding="utf8")
    print(f"{len(changed)} of {len(base)} queries have an exact alternative")


if __name__ == "__main__":
    main()
