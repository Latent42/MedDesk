"""Offline verification of authorized local shards. See DATA_USE.md."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATASETS = ("drishti", "rimone", "refuge")


def verify(directory, selected):
    manifest = json.loads((ROOT / "sources.json").read_text(encoding="utf-8"))
    for name in selected:
        entry, = [m for m in manifest if name in m["rfilename"]]
        path = directory / (name + ".parquet")
        if not path.is_file():
            raise SystemExit(f"Missing {path.name}. Check eval/DATA_USE.md before obtaining data.")
        with path.open("rb") as source:
            digest = hashlib.file_digest(source, "sha256").hexdigest()
        if digest != entry["lfs"]["sha256"]:
            raise SystemExit(f"Checksum mismatch for {path.name}")
        print(f"{path.name} verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("datasets", nargs="*", metavar="DATASET",
                        help="drishti, rimone or refuge (default: all)")
    args = parser.parse_args()
    if set(args.datasets).difference(DATASETS):
        parser.error("Use drishti, rimone or refuge.")
    verify(ROOT / "data", args.datasets or DATASETS)
