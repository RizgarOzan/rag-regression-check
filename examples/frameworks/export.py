"""Write only query IDs, labels and ranked IDs, never retrieved passages."""
import json
from pathlib import Path


def llama_index(qid, result):
    return {"id": qid, "relevant": list(result.expected_ids),
            "retrieved": list(result.retrieved_ids)}


def haystack(qid, gold, hits):
    return {"id": qid, "relevant": [doc.id for doc in gold],
            "retrieved": [doc.id for doc in hits]}


def save(rows, path):
    Path(path).write_text(json.dumps(rows, indent=2), encoding="utf-8")
