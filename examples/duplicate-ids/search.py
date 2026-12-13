"""Compare two exact-copy tie policies on the same SQLite FTS5 search."""
import argparse
import json
from pathlib import Path
import re
import sqlite3



def search(corpus, queries, labels):
    db = sqlite3.connect(":memory:")
    try:
        db.execute("CREATE VIRTUAL TABLE docs USING fts5(doc UNINDEXED, title, body)")
        db.executemany("INSERT INTO docs VALUES (?, ?, ?)",
                       ((d["_id"], d["title"], d["text"]) for d in corpus))
        runs = []
        for direction in ("ASC", "DESC"):
            rows = []
            for label in labels:
                terms = sorted(set(re.findall(r"[^\W_]+", queries[label["id"]].lower())))
                expression = " OR ".join(f'"{word}"' for word in terms)
                hits = db.execute(
                    "SELECT doc FROM docs WHERE docs MATCH ? "
                    f"ORDER BY bm25(docs), title, body, doc {direction} LIMIT 10",
                    (expression,))
                rows.append(dict(label, retrieved=[doc for doc, in hits]))
            runs.append(rows)
        return runs
    finally:
        db.close()


if __name__ == "__main__":
    import pyarrow.parquet as pq
    from replay import replay

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    corpus, queries, labels = [pq.read_table(args.data / f"{key}.parquet").to_pylist()
                               for key in ("corpus", "queries", "qrels")]
    runs = search(corpus, {q["_id"]: q["text"] for q in queries}, replay(corpus, labels)[0])
    args.out.mkdir(exist_ok=True, parents=True)
    for name, rows in zip(("asc", "desc"), runs):
        (args.out / f"{name}.json").write_text(json.dumps(rows, indent=2), encoding="utf8")
    print(f"SQLite {sqlite3.sqlite_version}. Queries with a different top ten:",
          sum(a != b for a, b in zip(*runs)))
