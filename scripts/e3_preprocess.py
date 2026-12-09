"""E3 - preprocessing, implementing the E2 decision lock.

No parameter here is chosen by this script: parser rules, masks, window size
and step, split points, vocabulary threshold and UNK policy all come from
docs/decisions/DECISION-LOG.md.

Usage:
    python scripts/e3_preprocess.py [--sample N] [--force]
"""

from __future__ import annotations

import argparse
import json
import sys
import zlib
from array import array
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bgllog.masking import template_of  # noqa: E402
from bgllog.parsing import parse_line  # noqa: E402
from bgllog.split import assign_splits, snap_boundaries  # noqa: E402
from bgllog.vocab import UNK_ID, build_vocab, encode  # noqa: E402
from bgllog.windowing import WINDOW_SIZE, WINDOW_STEP, build_windows  # noqa: E402

RAW_LOG = ROOT / "data" / "raw" / "BGL.log"
PROCESSED = ROOT / "data" / "processed"
TABLES = ROOT / "reports" / "tables"

MIN_TRAIN_COUNT = 5
E1_TEMPLATE_COUNT = 4372
TEMPLATE_TOLERANCE = 0.01
SPLITS = ("train", "validation", "test")


def scan(path: Path, limit: int | None) -> dict:
    ts = array("q")
    template_crc = array("I")
    alert = bytearray()
    templates: dict[int, str] = {}
    counts = {"lines": 0, "parsed": 0, "malformed": 0, "empty": 0}

    with path.open("r", encoding="utf-8", errors="replace", newline="") as fh:
        for line in fh:
            if limit is not None and counts["lines"] >= limit:
                break
            counts["lines"] += 1
            parsed = parse_line(line)
            if parsed is None:
                counts["malformed"] += 1
                continue
            counts["parsed"] += 1
            counts["empty"] += parsed.message == ""
            template = template_of(parsed.message)
            crc = zlib.crc32(template.encode("utf-8"))
            known = templates.get(crc)
            if known is None:
                templates[crc] = template
            elif known != template:
                raise RuntimeError("template hash collision; use a stronger hash")
            ts.append(parsed.ts_us)
            template_crc.append(crc)
            alert.append(1 if parsed.is_alert else 0)

    if counts["parsed"] != len(ts) or counts["parsed"] != len(template_crc):
        raise RuntimeError("array length mismatch")
    return {
        "ts_us": np.frombuffer(ts, dtype=np.int64),
        "crc": np.frombuffer(template_crc, dtype=np.uint32),
        "alert": np.frombuffer(bytes(alert), dtype=np.uint8).astype(bool),
        "templates": templates,
        "counts": counts,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sample", type=int, nargs="?", const=200_000, default=None)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)

    suffix = "_sample" if args.sample else ""
    outputs = {
        "windows": PROCESSED / f"windows_X{suffix}.npy",
        "meta": PROCESSED / f"windows_meta{suffix}.parquet",
        "vocab": PROCESSED / f"vocab{suffix}.json",
        "manifest": TABLES / f"e3_manifest{suffix}.json",
    }
    if outputs["manifest"].exists() and not args.force:
        print(f"manifest exists, reusing: {outputs['manifest'].relative_to(ROOT)} (use --force)")
        return 0

    data = scan(RAW_LOG, args.sample)
    ts, crc, alert = data["ts_us"], data["crc"], data["alert"]
    templates = data["templates"]

    order = np.argsort(ts, kind="stable")
    boundaries = snap_boundaries(ts[order])
    split = assign_splits(ts, boundaries)

    train_counts: Counter[str] = Counter()
    for index in np.flatnonzero(split == 0):
        train_counts[templates[int(crc[index])]] += 1
    vocab = build_vocab(train_counts, min_count=MIN_TRAIN_COUNT)

    ids = np.array([encode(templates[int(c)], vocab) for c in crc], dtype=np.int32)

    windows_parts, meta_parts, split_report = [], [], {}
    for split_id, name in enumerate(SPLITS):
        mask = split == split_id
        windows, meta = build_windows(ids[mask], alert[mask], ts[mask], name)
        windows_parts.append(windows)
        meta_parts.append(meta)
        split_report[name] = {
            "events": int(mask.sum()),
            "alerts": int(alert[mask].sum()),
            "alert_rate": round(float(alert[mask].mean()), 4),
            "windows": int(len(windows)),
            "unknown_share": round(float((ids[mask] == UNK_ID).mean()), 4),
            "first_ts_us": int(ts[mask].min()) if mask.any() else None,
            "last_ts_us": int(ts[mask].max()) if mask.any() else None,
        }

    if not windows_parts or all(len(part) == 0 for part in windows_parts):
        print("no usable windows", file=sys.stderr)
        return 2

    PROCESSED.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    windows_X = np.concatenate(windows_parts)
    meta = pd.concat(meta_parts, ignore_index=True)
    np.save(outputs["windows"], windows_X)
    meta.to_parquet(outputs["meta"], index=False)
    outputs["vocab"].write_text(json.dumps(vocab, indent=1, sort_keys=False), encoding="utf-8")

    template_count = len(templates)
    relative_diff = abs(template_count - E1_TEMPLATE_COUNT) / E1_TEMPLATE_COUNT
    sample_mode = args.sample is not None
    manifest = {
        "stage": "E3",
        "sample_limit": args.sample,
        "counts": data["counts"],
        "templates": {
            "overall": template_count,
            "e1_reference": E1_TEMPLATE_COUNT if not sample_mode else None,
            "relative_diff": None if sample_mode else round(relative_diff, 6),
            "within_tolerance": None if sample_mode else relative_diff <= TEMPLATE_TOLERANCE,
            "tolerance": TEMPLATE_TOLERANCE,
            "note": "sample mode: the full-corpus template tolerance does not apply" if sample_mode else "",
        },
        "vocab": {
            "size": len(vocab),
            "unk_id": UNK_ID,
            "min_train_count": MIN_TRAIN_COUNT,
            "train_templates": len(train_counts),
        },
        "split_boundaries_us": boundaries,
        "splits": split_report,
        "windows": {
            "size": WINDOW_SIZE,
            "step": WINDOW_STEP,
            "total": int(len(windows_X)),
            "shape": list(windows_X.shape),
            "positive_share": round(float(meta["label"].mean()), 4),
        },
    }
    outputs["manifest"].write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    if sample_mode:
        print(f"windows {windows_X.shape}, templates {template_count}, vocab {len(vocab)} (sample)")
    else:
        print(f"windows {windows_X.shape}, templates {template_count} "
              f"(E1 {E1_TEMPLATE_COUNT}, diff {relative_diff:.4%}), vocab {len(vocab)}")
    for name in SPLITS:
        row = split_report[name]
        print(f"  {name:<10} events {row['events']:>9,}  alerts {row['alerts']:>7,}  "
              f"windows {row['windows']:>7,}  UNK {row['unknown_share']:.2%}")
    if manifest["templates"]["within_tolerance"] is False:
        print("template count outside tolerance", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
