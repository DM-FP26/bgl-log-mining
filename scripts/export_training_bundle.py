#!/usr/bin/env python3
"""Build the zip a friend needs to run E4 on a GPU machine.

Contains only E3 outputs and a README with the protocol. Nothing is written
back into git; the archive is meant to be sent directly.

Usage:
    python scripts/export_training_bundle.py [--out dist/e4_bundle.zip]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = [
    "data/processed/windows_X.npy",
    "data/processed/windows_meta.parquet",
    "data/processed/vocab.json",
    "reports/tables/e3_manifest.json",
]

README = """E4 training bundle
==================

What this is: the E3 preprocessed windows for the BGL rebuild, ready for the
E4 GRU run. No raw log, no test evaluation.

Files
-----
{files}

Checksums (sha256)
------------------
{checksums}

How to run
----------
1. clone the repo at commit {commit} (or pull that branch)
2. install:  pip install -r requirements.txt
   plus the torch build matching your CUDA (report the version)
3. unzip this archive at the repo root, so the files land in place
4. train:
       python scripts/e4_train_gru.py --device cuda
   if the run dies, continue with:
       python scripts/e4_train_gru.py --resume <run_dir>
   (the run dir is printed at start; last.pt is written every epoch)

Rules
-----
- use the train split for fitting and the validation split for selection;
- never evaluate the test split; the training script has no test path at all;
- keep the seed from the code (42); report python/torch/CUDA versions.

What to send back
-----------------
Zip the whole run directory under artifacts/runs/e4_* :
config.json, env.json, history.csv, metrics.json, last.pt, best.pt
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", default="dist/e4_training_bundle.zip")
    args = parser.parse_args(argv)

    missing = [name for name in FILES if not (ROOT / name).exists()]
    if missing:
        raise SystemExit(f"missing inputs, run E3 first: {missing}")

    checksums = {}
    for name in FILES:
        digest = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        checksums[name] = digest

    try:
        commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"],
                                         cwd=ROOT, text=True).strip()
    except Exception:
        commit = "unknown"

    readme = README.format(files="\n".join(f"- {name}" for name in FILES),
                           checksums=json.dumps(checksums, indent=2), commit=commit)
    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in FILES:
            archive.write(ROOT / name, name)
        archive.writestr("README.txt", readme)

    size_mb = out.stat().st_size / 1_000_000
    print(f"wrote {out.relative_to(ROOT)} ({size_mb:.1f} MB) from commit {commit}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
