#!/usr/bin/env python3
"""E0 - setup gate: verify the raw BGL log and emit a dataset manifest.

Checks the log against the published Loghub figures (line count, alert
count), confirms encoding and timestamp ordering, and records the
environment. No analysis of message content happens here.

Idempotent: an existing manifest is reused unless --force is given.
--sample N reads only the first N lines and skips the published-figure
comparison, so it never pretends a partial scan is a full one.

Exit code is 0 only when every check passes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
import tomllib
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "configs" / "base.toml"

# label epoch date node timestamp node_repeat type component level -> message
FIELDS_BEFORE_MESSAGE = 9
TIMESTAMP_FIELD = 4
LABEL_FIELD = 0
NON_ALERT_LABEL = "-"


def load_config(path: Path = CONFIG_PATH) -> dict:
    with path.open("rb") as fh:
        return tomllib.load(fh)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def scan_log(path: Path, limit: int | None = None) -> dict:
    """Single streaming pass over the log."""
    labels: Counter[str] = Counter()
    stats = {
        "line_count": 0,
        "empty_message_lines": 0,
        "encoding_replacement_lines": 0,
        "carriage_return_lines": 0,
        "timestamps_out_of_order": 0,
        "duplicate_timestamps": 0,
        "field_count_min": None,
        "field_count_max": 0,
    }
    first_ts: str | None = None
    last_ts: str | None = None
    prev_ts: str | None = None

    with path.open("r", encoding="utf-8", errors="replace", newline="") as fh:
        for line in fh:
            if limit is not None and stats["line_count"] >= limit:
                break
            stats["line_count"] += 1

            if line.endswith("\r\n"):
                stats["carriage_return_lines"] += 1
            if "\ufffd" in line:
                stats["encoding_replacement_lines"] += 1

            parts = line.split()
            nf = len(parts)
            stats["field_count_min"] = nf if stats["field_count_min"] is None else min(stats["field_count_min"], nf)
            stats["field_count_max"] = max(stats["field_count_max"], nf)

            if nf < FIELDS_BEFORE_MESSAGE:
                # Malformed for this dataset; counted through field_count_min only.
                continue

            labels[parts[LABEL_FIELD]] += 1
            if nf == FIELDS_BEFORE_MESSAGE:
                stats["empty_message_lines"] += 1

            ts = parts[TIMESTAMP_FIELD]
            if first_ts is None:
                first_ts = ts
            if prev_ts is not None:
                if ts < prev_ts:
                    stats["timestamps_out_of_order"] += 1
                elif ts == prev_ts:
                    stats["duplicate_timestamps"] += 1
            prev_ts = ts
            last_ts = ts

    alert_tags = {tag: count for tag, count in labels.items() if tag != NON_ALERT_LABEL}
    non_alert = labels.get(NON_ALERT_LABEL, 0)
    stats.update(
        {
            "first_timestamp": first_ts,
            "last_timestamp": last_ts,
            "span_days": _span_days(first_ts, last_ts),
            "non_alert_lines": non_alert,
            "alert_lines": sum(alert_tags.values()),
            "alert_tag_count": len(alert_tags),
            "alert_tags": dict(sorted(alert_tags.items(), key=lambda kv: kv[1], reverse=True)),
        }
    )
    return stats


def _span_days(first_ts: str | None, last_ts: str | None) -> float | None:
    if not first_ts or not last_ts:
        return None
    fmt = "%Y-%m-%d-%H.%M.%S.%f"
    delta = datetime.strptime(last_ts, fmt) - datetime.strptime(first_ts, fmt)
    return round(delta.total_seconds() / 86400, 3)


def published_checks(stats: dict, dataset: dict) -> dict:
    checks = {}
    for name, published in (
        ("line_count", dataset["published_line_count"]),
        ("alert_lines", dataset["published_alert_count"]),
    ):
        actual = stats[name]
        relative_diff = abs(actual - published) / published
        checks[name] = {
            "actual": actual,
            "published": published,
            "relative_diff": round(relative_diff, 6),
            "within_tolerance": relative_diff <= dataset["tolerance"],
        }
    return checks


def environment(seed: int) -> dict:
    return {
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "seed": seed,
    }


def build_manifest(log_path: Path, config: dict, sample: int | None) -> dict:
    dataset = config["dataset"]
    stats = scan_log(log_path, limit=sample)
    manifest = {
        "stage": "E0",
        "dataset": dataset["name"],
        "source": dataset["source"],
        "raw_log": str(log_path.relative_to(ROOT)) if log_path.is_relative_to(ROOT) else str(log_path),
        "size_bytes": log_path.stat().st_size,
        "sample_limit": sample,
        "is_sample": sample is not None,
        "sha256": None if sample is not None else sha256_file(log_path),
        "counts": stats,
        "environment": environment(config["run"]["seed"]),
    }
    if sample is None:
        manifest["published_checks"] = published_checks(stats, dataset)
        manifest["gate_passed"] = all(c["within_tolerance"] for c in manifest["published_checks"].values())
    else:
        manifest["published_checks"] = None
        manifest["gate_passed"] = None
    return manifest


def sanity_checks(stats: dict) -> list[str]:
    problems = []
    if stats["timestamps_out_of_order"]:
        problems.append(f"{stats['timestamps_out_of_order']} lines are out of chronological order")
    if stats["encoding_replacement_lines"]:
        problems.append(f"{stats['encoding_replacement_lines']} lines needed encoding replacement")
    if stats["field_count_min"] is not None and stats["field_count_min"] < FIELDS_BEFORE_MESSAGE:
        problems.append(f"shortest line has {stats['field_count_min']} fields, expected at least {FIELDS_BEFORE_MESSAGE}")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sample", type=int, nargs="?", const=200_000, default=None,
                        help="scan only the first N lines (default 200000)")
    parser.add_argument("--force", action="store_true", help="recompute even if the manifest exists")
    args = parser.parse_args(argv)

    config = load_config()
    log_path = ROOT / config["paths"]["raw_log"]
    reports_dir = ROOT / config["paths"]["reports_dir"] / "tables"
    suffix = "_sample" if args.sample is not None else ""
    out_path = reports_dir / f"e0_dataset_manifest{suffix}.json"

    if out_path.exists() and not args.force:
        print(f"manifest exists, reusing: {out_path.relative_to(ROOT)} (use --force to recompute)")
        return 0

    if not log_path.exists():
        print(f"missing raw log: {log_path}", file=sys.stderr)
        return 2

    manifest = build_manifest(log_path, config, args.sample)
    reports_dir.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    counts = manifest["counts"]
    print(f"wrote {out_path.relative_to(ROOT)}")
    print(f"  lines            {counts['line_count']:,}")
    print(f"  alerts           {counts['alert_lines']:,}")
    print(f"  non-alerts       {counts['non_alert_lines']:,}")
    print(f"  alert tags       {counts['alert_tag_count']}")
    print(f"  empty messages   {counts['empty_message_lines']:,}")
    print(f"  span (days)      {counts['span_days']}")
    print(f"  out of order     {counts['timestamps_out_of_order']}")
    print(f"  dup timestamps   {counts['duplicate_timestamps']}")
    print(f"  utf8 replaced    {counts['encoding_replacement_lines']}")
    print(f"  sha256           {manifest['sha256']}")

    problems = sanity_checks(counts)
    if manifest["published_checks"]:
        for name, check in manifest["published_checks"].items():
            mark = "ok" if check["within_tolerance"] else "MISMATCH"
            print(f"  {name:<16} {check['actual']:,} vs published {check['published']:,} "
                  f"({check['relative_diff']:.4%}) -> {mark}")
            if not check["within_tolerance"]:
                problems.append(f"{name} differs from the published figure by {check['relative_diff']:.2%}")

    if problems:
        print("\nGATE FAILED", file=sys.stderr)
        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)
        return 1
    print("\ngate passed" if manifest["gate_passed"] else "\nsample scan finished")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
