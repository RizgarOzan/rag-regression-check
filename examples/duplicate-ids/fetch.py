"""Fetch a pinned public dataset and verify each file before saving."""
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

REV = "63ac9f026e8f6b85dc0622f3d630ed7a1758e9ec"
BASE = f"https://huggingface.co/datasets/mteb/NanoArguAnaRetrieval/resolve/{REV}"
HASHES = {
    "corpus": "d0782a8feabeb9713f7a37a681adbad2efb0faf4b660f14fe5cf1ac690d67342",
    "qrels": "8f6558ec54c04f1fb85b77d97a1a3ef39a56a49fc407b58f8e515efc09ed8e43",
    "queries": "5020ba08255bc32c333801f4ed3524ddf0e58b331ad9155a8548bff4f3486cdd",
}


def fetch(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for key, expected in HASHES.items():
        target = folder / f"{key}.parquet"
        if target.exists():
            data = target.read_bytes()
        else:
            with urlopen(f"{BASE}/{key}/train-00000-of-00001.parquet", timeout=45) as response:
                data = response.read()
        if sha256(data).hexdigest() != expected:
            raise ValueError(f"Unexpected digest for {key}")
        if not target.exists():
            with target.open("xb") as out:
                out.write(data)
        print(f"{key} verified")


if __name__ == "__main__":
    fetch(Path(".rankings/nano/data"))
