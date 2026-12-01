"""BGL log mining, readable version: download, parse, audit, eight EDA figures.

Stages 0-1 of the project in one file. Stages 2-6 are explained in README.md and
walkthrough.ipynb; they read their numbers from ../reports/results.json.
"""

# ======================================================================================
# CONFIG: paths, constants, the three regexes that define a well-formed line
# ======================================================================================
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import statistics
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import requests  # noqa: E402

HERE = Path(__file__).resolve().parent
URL = "https://zenodo.org/records/8196385/files/BGL.zip?download=1"
LOCAL_LOG_CANDIDATES = [HERE / "data" / "BGL.log", HERE.parent / "data" / "raw" / "BGL.log"]
FIG_DIR = HERE / "figures"
OUT_DIR = HERE / "out"

EXPECTED_LINES = 4_747_963
EXPECTED_ALERTS = 348_460
BURST_GAP = 300       # seconds; consecutive alert lines further apart than this start a new burst
GAP_HOURS = 3600      # a silent stretch longer than this is reported as a time gap
MIN_TAG_LINES = 100   # alert tags below this many lines are flagged as rare
JUNK_NODES = ("-", "NULL", "UNKNOWN_LOCATION")

_TS_RE = re.compile(r"^\d{9,11}$")
_DATE_RE = re.compile(r"^\d{4}\.\d{2}\.\d{2}$")
_TIME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-\d{2}\.\d{2}\.\d{2}\.\d+$")


# ======================================================================================
# DOWNLOAD: use a local copy when one exists, otherwise fetch the 57 MB zip once
# ======================================================================================
def find_or_download_log() -> Path:
    """Return the first local BGL.log; download and unzip it only when no copy exists."""
    for path in LOCAL_LOG_CANDIDATES:
        if path.exists():
            print(f"log: {path}")
            return path
    data_dir = HERE / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    zip_path = data_dir / "BGL.zip"
    print(f"log: none locally, downloading {URL} (57 MB)...")
    try:
        with requests.get(URL, stream=True, timeout=60) as resp:
            resp.raise_for_status()
            with open(zip_path, "wb") as fh:
                for chunk in resp.iter_content(chunk_size=1 << 20):
                    fh.write(chunk)
        with zipfile.ZipFile(zip_path) as zf:
            zf.extract("BGL.log", data_dir)
    except Exception as exc:
        print(f"Download failed: {exc}. Place BGL.log at real-dev/data/BGL.log.")
        raise SystemExit(2)
    return data_dir / "BGL.log"


# ======================================================================================
# PARSE + SCAN: one pass, counters only; the file is never held in memory
# ======================================================================================
def parse_line(line: str) -> dict | None:
    """Split one raw line into its fields. Returns None when the layout does not match."""
    raw = line.rstrip("\r\n")
    head = raw.split(" ", 5)
    if len(head) < 6:
        return None
    label, ts, date, node, time_full, rest = head
    if not (_TS_RE.match(ts) and _DATE_RE.match(date) and _TIME_RE.match(time_full)):
        return None
    has_repeat = rest.split(" ", 1)[0] == node
    parts = rest.split(" ", 4 if has_repeat else 3)
    if has_repeat:
        if len(parts) < 4:
            return None
        _, typ, comp, level, *tail = parts
    else:
        if len(parts) < 3:
            return None
        typ, comp, level, *tail = parts
    return {
        "label": label, "is_alert": label != "-", "ts": int(ts), "date": date, "node": node,
        "type": typ, "component": comp, "level": level, "content": tail[0] if tail else "",
        "has_repeat": has_repeat,
    }


def scan(path: Path, limit: int | None = None, offset: int = 0) -> dict:
    """Stream the log once and count everything the audit and the eight figures need."""
    seen: set[int] = set()          # 8-byte hashes of whole lines, for exact duplicates
    tags: Counter = Counter()       # alert tag -> lines
    levels, levels_alert = Counter(), Counter()
    components, components_alert = Counter(), Counter()
    nodes, nodes_alert = Counter(), Counter()
    dates, dates_alert = Counter(), Counter()
    lengths: list[int] = []
    alert_ts: list[int] = []
    gaps: list[int] = []

    n_lines = n_malformed = n_empty = n_missing_repeat = n_junk = 0
    n_dup = n_non_ascii = n_out_of_order = n_alert = 0
    first_date = last_date = ""
    ts_high: int | None = None

    with open(path, "r", encoding="utf-8", errors="replace", newline="\n") as fh:
        for i, line in enumerate(fh):
            if i < offset:
                continue
            if limit is not None and n_lines >= limit:
                break
            text = line.rstrip("\r\n")
            n_lines += 1
            if not text.isascii():
                n_non_ascii += 1
            digest = int.from_bytes(hashlib.blake2b(text.encode("utf-8"), digest_size=8).digest(), "big")
            if digest in seen:
                n_dup += 1
            else:
                seen.add(digest)

            rec = parse_line(text)
            if rec is None:
                n_malformed += 1
                continue
            date, node, level = rec["date"], rec["node"], rec["level"]
            first_date = first_date or date
            last_date = date
            content = rec["content"]
            lengths.append(len(content))
            n_empty += content == ""
            n_missing_repeat += not rec["has_repeat"]
            n_junk += node in JUNK_NODES
            ts = rec["ts"]
            if ts_high is not None and ts < ts_high:
                n_out_of_order += 1
            elif ts_high is not None and ts - ts_high > GAP_HOURS:
                gaps.append(ts - ts_high)
            ts_high = ts if ts_high is None else max(ts_high, ts)

            is_alert = rec["is_alert"]
            if is_alert:
                n_alert += 1
                alert_ts.append(ts)
                tags[rec["label"]] += 1
            levels[level] += 1
            levels_alert[level] += is_alert
            components[rec["component"]] += 1
            components_alert[rec["component"]] += is_alert
            nodes[node] += 1
            nodes_alert[node] += is_alert
            dates[date] += 1
            dates_alert[date] += is_alert

    sizes: list[int] = []
    if alert_ts:
        breaks = [i for i in range(1, len(alert_ts)) if alert_ts[i] - alert_ts[i - 1] > BURST_GAP]
        sizes = [b - a for a, b in zip([0] + breaks, breaks + [len(alert_ts)])]
    fatal_lines = levels.get("FATAL", 0)

    return {
        "n_lines": n_lines, "n_alert_lines": n_alert, "alert_ratio": n_alert / n_lines,
        "n_malformed": n_malformed, "n_empty_content": n_empty,
        "n_missing_node_repeat": n_missing_repeat, "n_junk_node": n_junk, "n_duplicate": n_dup,
        "n_non_ascii": n_non_ascii, "n_out_of_order": n_out_of_order,
        "n_gaps_over_1h": len(gaps), "max_gap_seconds": max(gaps, default=0),
        "n_bursts": len(sizes), "median_burst_size": int(statistics.median(sizes)) if sizes else 0,
        "max_burst_size": max(sizes, default=0),
        "share_in_bursts_ge10": sum(s for s in sizes if s >= 10) / len(alert_ts) if alert_ts else 0.0,
        "n_tags": len(tags), "n_levels": len(levels), "n_components": len(components),
        "n_nodes": len(nodes), "fatal_lines": fatal_lines,
        "fatal_not_alert": fatal_lines - levels_alert.get("FATAL", 0),
        "median_chars": statistics.median(lengths) if lengths else 0,
        "max_chars": max(lengths, default=0),
        "first_date": first_date, "last_date": last_date,
        "_tags": tags, "_levels": levels, "_levels_alert": levels_alert,
        "_components": components, "_components_alert": components_alert,
        "_nodes": nodes, "_nodes_alert": nodes_alert,
        "_dates": dates, "_dates_alert": dates_alert,
        "_lengths": lengths, "_alert_ts": alert_ts,
    }


# ======================================================================================
# FIGURES + MAIN: eight PNGs, three CSVs, one JSON, one honesty check
# ======================================================================================
def savefig(fig, path: Path) -> None:
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def make_figures(s: dict, fig_dir: Path) -> None:
    fig_dir.mkdir(parents=True, exist_ok=True)
    n, n_alert = s["n_lines"], s["n_alert_lines"]

    fig, ax = plt.subplots(figsize=(6, 4.5))
    vals = [n - n_alert, n_alert]
    ax.bar(["non-alert", "alert"], vals, color=["#4C78A8", "#E45756"])
    for i, v in enumerate(vals):
        ax.text(i, v, f"{v:,}\n({100 * v / n:.2f}%)", ha="center", va="bottom")
    ax.set_title(f"Alert lines are {100 * n_alert / n:.1f}% of the log")
    ax.set_ylabel("Number of lines")
    ax.set_ylim(0, n * 1.15)
    savefig(fig, fig_dir / "eda_alert_ratio.png")

    top = s["_tags"].most_common(20)[::-1]
    fig, ax = plt.subplots(figsize=(7, 6))
    ax.barh([t for t, _ in top], [c for _, c in top], color="#E45756")
    ax.set_xscale("log")
    ax.set_title("Top 20 alert tags")
    ax.set_xlabel("Number of lines (log scale)")
    ax.set_ylabel("Alert tag")
    savefig(fig, fig_dir / "eda_alert_tags.png")

    days = sorted(s["_dates"])
    x = [datetime.strptime(d, "%Y.%m.%d") for d in days]
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.bar(x, [s["_dates"][d] for d in days], width=0.9, color="#9ecae1", label="all lines")
    ax.bar(x, [s["_dates_alert"].get(d, 0) for d in days], width=0.9, color="#E45756", label="alert lines")
    ax.set_yscale("log")
    ax.set_title("Lines per day, with alert lines overlaid")
    ax.set_xlabel("Date")
    ax.set_ylabel("Lines per day (log scale)")
    ax.legend()
    savefig(fig, fig_dir / "eda_lines_per_day.png")

    hours = Counter(datetime.fromtimestamp(ts, timezone.utc).replace(minute=0, second=0, microsecond=0)
                    for ts in s["_alert_ts"])
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.vlines(list(hours), 0.5, list(hours.values()), color="#E45756", linewidth=1.2)
    ax.set_yscale("log")
    ax.set_ylim(0.5, max(hours.values()) * 2)
    ax.set_title(f"Alert lines per hour: {s['share_in_bursts_ge10']:.1%} of alert lines sit in bursts of 10 or more")
    ax.set_xlabel("Time (UTC)")
    ax.set_ylabel("Alert lines per hour (log scale)")
    savefig(fig, fig_dir / "eda_alert_bursts.png")

    lv = [name for name, c in s["_levels"].items() if c >= MIN_TAG_LINES]
    lv.sort(key=lambda name: s["_levels"][name], reverse=True)
    non_alert = [s["_levels"][name] - s["_levels_alert"].get(name, 0) for name in lv]
    alert = [s["_levels_alert"].get(name, 0) for name in lv]
    pos = list(range(len(lv)))
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar([p - 0.2 for p in pos], non_alert, 0.4, color="#4C78A8", label="non-alert")
    ax.bar([p + 0.2 for p in pos], alert, 0.4, color="#E45756", label="alert")
    ax.set_xticks(pos)
    ax.set_xticklabels(lv)
    ax.set_yscale("log")
    ax.set_title("Log level by alert label: FATAL is not the same as alert")
    ax.set_xlabel("Level")
    ax.set_ylabel("Number of lines (log scale)")
    ax.legend()
    savefig(fig, fig_dir / "eda_level_by_alert.png")

    comps = s["_components"].most_common(10)
    names = [c for c, _ in comps]
    counts = [k for _, k in comps]
    rates = [100 * s["_components_alert"].get(c, 0) / k for c, k in comps]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    axes[0].bar(names, counts, color="#4C78A8")
    axes[0].set_yscale("log")
    axes[0].set_title("Lines per component")
    axes[0].set_ylabel("Lines (log scale)")
    axes[1].bar(names, rates, color="#E45756")
    axes[1].set_title("Alert rate per component")
    axes[1].set_ylabel("% of lines that are alerts")
    for a in axes:
        a.set_xlabel("Component")
        a.tick_params(axis="x", rotation=45)
    savefig(fig, fig_dir / "eda_component.png")

    by_vol = sorted(s["_nodes"].items(), key=lambda kv: kv[1], reverse=True)[:20][::-1]
    by_rate = sorted(((node, 100 * s["_nodes_alert"].get(node, 0) / c)
                      for node, c in s["_nodes"].items() if c >= 1000), key=lambda kv: kv[1], reverse=True)[:20][::-1]
    fig, axes = plt.subplots(1, 2, figsize=(13, 6.5))
    axes[0].barh([k for k, _ in by_vol], [v for _, v in by_vol], color="#4C78A8")
    axes[0].set_title("Top 20 nodes by line count")
    axes[0].set_xlabel("Number of lines")
    axes[1].barh([k for k, _ in by_rate], [v for _, v in by_rate], color="#E45756")
    axes[1].set_title("Top 20 nodes by alert rate (at least 1000 lines)")
    axes[1].set_xlabel("% of lines that are alerts")
    for a in axes:
        a.set_ylabel("Node")
        a.tick_params(axis="y", labelsize=7)
        a.tick_params(axis="x", rotation=45)
    savefig(fig, fig_dir / "eda_top_nodes.png")

    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.hist(s["_lengths"], bins=60, color="#4C78A8")
    ax.set_yscale("log")
    ax.set_title("Distribution of log message length")
    ax.set_xlabel("Message length (characters)")
    ax.set_ylabel("Number of lines (log scale)")
    savefig(fig, fig_dir / "eda_msg_length.png")


def write_outputs(s: dict, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    public = {k: v for k, v in s.items() if not k.startswith("_")}
    (out_dir / "summary.json").write_text(json.dumps(public, indent=2) + "\n", encoding="utf-8")

    with open(out_dir / "alert_tags.csv", "w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["alert_tag", "n_lines", "fewer_than_100"])
        for tag, count in s["_tags"].most_common():
            writer.writerow([tag, count, count < MIN_TAG_LINES])

    with open(out_dir / "field_values.csv", "w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["field", "value", "n_lines", "alert_rate"])
        for field, counts, alerts in [("component", s["_components"], s["_components_alert"]),
                                      ("level", s["_levels"], s["_levels_alert"])]:
            for value, count in counts.most_common():
                writer.writerow([field, value, count, alerts.get(value, 0) / count])


def compare_with_official(s: dict) -> int:
    """Full run only: print own value vs the committed reports/results.json value."""
    path = HERE.parent / "reports" / "results.json"
    if not path.exists():
        print(f"\n{path} not found, skipping the comparison.")
        return 0
    r = json.loads(path.read_text(encoding="utf-8"))
    d, dirty, b = r["dataset"], r["dirty_data"], r["dataset"]["alert_bursts"]
    rows = [
        ("n_lines", s["n_lines"], d["n_lines"]),
        ("n_alert_lines", s["n_alert_lines"], d["n_alert_lines"]),
        ("n_nodes", s["n_nodes"], d["n_distinct_nodes"]),
        ("n_components", s["n_components"], d["n_distinct_components"]),
        ("n_levels", s["n_levels"], d["n_distinct_levels"]),
        ("n_tags", s["n_tags"], d["n_distinct_alert_tags"]),
        ("median_chars", s["median_chars"], d["median_message_chars"]),
        ("max_chars", s["max_chars"], d["max_message_chars"]),
        ("fatal_lines", s["fatal_lines"], d["fatal_level_lines"]),
        ("fatal_not_alert", s["fatal_not_alert"], d["fatal_level_not_alert"]),
        ("n_malformed", s["n_malformed"], dirty["malformed_lines"]),
        ("n_empty_content", s["n_empty_content"], dirty["empty_content"]),
        ("n_junk_node", s["n_junk_node"], dirty["node_is_dash_NULL_or_UNKNOWN"]),
        ("n_missing_node_repeat", s["n_missing_node_repeat"], dirty["missing_node_repeat_field"]),
        ("n_non_ascii", s["n_non_ascii"], dirty["non_ascii_lines"]),
        ("n_duplicate", s["n_duplicate"], dirty["duplicate_lines"]),
        ("n_out_of_order", s["n_out_of_order"], dirty["timestamps_out_of_order"]),
        ("n_gaps_over_1h", s["n_gaps_over_1h"], dirty["n_time_gaps_over_1h"]),
        ("n_bursts", s["n_bursts"], b["n_bursts"]),
        ("median_burst_size", s["median_burst_size"], b["median_burst_size"]),
        ("max_burst_size", s["max_burst_size"], b["max_burst_size"]),
        ("share_in_bursts_ge10", s["share_in_bursts_ge10"], b["share_alerts_in_bursts_ge10"]),
    ]

    def fmt(v):
        return f"{v:,}" if isinstance(v, int) else f"{v:.6f}"

    print(f"\n{'key':24s} {'this run':>16s} {'results.json':>16s}  verdict")
    bad = 0
    for name, own, official in rows:
        ok = float(own) == float(official)
        bad += not ok
        print(f"{name:24s} {fmt(own):>16s} {fmt(official):>16s}  {'OK' if ok else 'MISMATCH'}")
    print(f"\nexpected {EXPECTED_LINES:,} lines / {EXPECTED_ALERTS:,} alerts; "
          f"got {s['n_lines']:,} / {s['n_alert_lines']:,}")
    return bad


def main() -> int:
    ap = argparse.ArgumentParser(description="Parse the BGL log and rebuild the stage-1 EDA outputs.")
    ap.add_argument("--sample", nargs="?", type=int, const=200_000, default=None,
                    help="scan only N lines (default 200000) into figures/sample and out/sample")
    ap.add_argument("--offset", type=int, default=3_000_000, help="skip the first M lines in --sample mode")
    args = ap.parse_args()

    fig_dir, out_dir = (FIG_DIR / "sample", OUT_DIR / "sample") if args.sample is not None else (FIG_DIR, OUT_DIR)
    stats = scan(find_or_download_log(), limit=args.sample, offset=args.offset if args.sample is not None else 0)
    write_outputs(stats, out_dir)
    make_figures(stats, fig_dir)
    for key, value in stats.items():
        if not key.startswith("_"):
            print(f"{key}: {value}")

    bad = compare_with_official(stats) if args.sample is None else 0
    return 3 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
