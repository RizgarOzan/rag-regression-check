"""Check Markdown findability using a local SQLite FTS5 index."""
import argparse
import json
from pathlib import Path
import re
import sqlite3


def rank(folder, queries, title_weight):
    root = folder.resolve(strict=True)
    db = sqlite3.connect(":memory:")
    try:
        db.execute("CREATE VIRTUAL TABLE pages USING fts5(path UNINDEXED,title,body)")
        pages = set()
        for path in sorted(root.rglob("*.md")):
            rel = path.relative_to(root)
            if any(part.startswith(".") for part in rel.parts) or not path.resolve().is_relative_to(root):
                continue
            body = path.read_text(encoding="utf-8-sig")
            heading = re.search(r"^# (.+)$", body, re.M)
            title = heading[1] if heading else path.stem
            pages.add(rel.as_posix())
            db.execute("INSERT INTO pages VALUES (?,?,?)", (rel.as_posix(), title, body))
        rows = []
        for n, item in enumerate(queries, 1):
            terms = re.findall(r"[^\W_]+", item["query"])
            if not terms or not item["relevant"] or not set(item["relevant"]) <= pages:
                raise ValueError(f"Check search terms and document paths in query {n}")
            expression = " OR ".join(f'"{term}"' for term in terms)
            hits = db.execute(
                "SELECT path FROM pages WHERE pages MATCH ? "
                "ORDER BY bm25(pages, 0, ?, 1), path LIMIT 10", (expression, title_weight))
            rows.append({"id": item["id"], "relevant": item["relevant"],
                         "retrieved": [path for path, in hits]})
        return rows
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("labels", type=Path)
    parser.add_argument("--title-weight", type=float, default=3)
    args = parser.parse_args()
    labels = json.loads(args.labels.read_text(encoding="utf-8-sig"))
    print(json.dumps(rank(args.folder, labels, args.title_weight), indent=2))
