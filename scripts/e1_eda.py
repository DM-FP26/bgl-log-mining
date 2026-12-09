#!/usr/bin/env python3
"""E1 - EDA. Measures the raw log to make E2 decisions supportable.

Nothing here is locked: masks are provisional, windows and splits are
candidates. Every output lands under reports/ so E2 can cite it.

Line grammar (verified against the file):
    label epoch date node timestamp [node_repeat] type component level message
node_repeat is absent on 306 lines and garbled on 8. 10 broken continuation
lines have no usable field structure and are excluded from the parsed frame.

Usage:
    python scripts/e1_eda.py prep [--sample N] [--force]
    python scripts/e1_eda.py analyse [--sample] [--only 1 3 4]
    python scripts/e1_eda.py all [--sample]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_LOG = ROOT / "data" / "raw" / "BGL.log"
INTERIM = ROOT / "data" / "interim"
TABLES = ROOT / "reports" / "tables"
FIGURES = ROOT / "reports" / "figures"

SEED = 42
DAY_US = 86_400_000_000

KNOWN_TYPES = {"RAS", "NULL"}
KNOWN_COMPONENTS = {"KERNEL", "APP", "DISCOVERY", "HARDWARE", "MMCS", "SERV_NET",
                    "MONITOR", "CMCS", "LINKCARD", "BGLMASTER"}
KNOWN_LEVELS = {"INFO", "WARNING", "ERROR", "SEVERE", "FATAL", "FAILURE", "DEBUG"}

# Provisional canonicalisation for message-type reconnaissance only.
# The final masking policy is an E2 decision.
_RE_MAC = re.compile(r"\b(?:[0-9A-Fa-f]{2}[:-]){5,}[0-9A-Fa-f]{2}\b")
_RE_IP = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")
_RE_NODE = re.compile(r"\b[A-Z]\d\d(?:-[A-Z0-9]+)+\b")
_RE_HEX = re.compile(r"\b0x[0-9A-Fa-f]+\b")
_RE_LONGHEX = re.compile(r"\b[0-9A-Fa-f]{8,}\b")
_RE_NUM = re.compile(r"(?<![A-Za-z0-9])\d+(?:\.\d+)?(?![A-Za-z0-9])")
_RE_WS = re.compile(r"\s+")


def canonicalise(message: str) -> str:
    previous = message
    for pattern, replacement in (
        (_RE_MAC, "<MAC>"), (_RE_IP, "<IP>"), (_RE_NODE, "<NODE>"),
        (_RE_HEX, "<HEX>"), (_RE_LONGHEX, "<HEX>"),
        (_RE_NUM, "<NUM>"), (_RE_WS, " "),
    ):
        message = pattern.sub(replacement, message)
    return message.strip() if message != previous else previous.strip()


class Encoder:
    def __init__(self) -> None:
        self.maps: dict[str, dict[str, int]] = {}
        self.values: dict[str, list[str]] = {}

    def __call__(self, field: str, value: str) -> int:
        mapping = self.maps.setdefault(field, {})
        index = mapping.get(value)
        if index is None:
            index = len(mapping)
            mapping[value] = index
            self.values.setdefault(field, []).append(value)
        return index


def prep(sample: int | None, force: bool) -> Path:
    suffix = "_sample" if sample else ""
    out = INTERIM / f"e1_events{suffix}.parquet"
    dict_path = INTERIM / f"e1_dicts{suffix}.json"
    templates_path = TABLES / f"e1_templates{suffix}.csv"
    summary_path = TABLES / f"e1_prep_summary{suffix}.json"
    if out.exists() and not force:
        print(f"reusing {out.relative_to(ROOT)} (use --force)")
        return out

    INTERIM.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)

    enc = Encoder()
    columns: dict[str, list] = {key: [] for key in
                                ("label", "epoch", "ts_us", "node", "type", "component",
                                 "level", "repeat", "msg_len", "template", "alert")}
    template_sample: dict[int, str] = {}
    template_first: dict[int, int] = {}
    counts = {"lines": 0, "parsed": 0, "malformed": 0, "empty_message": 0,
              "non_ascii": 0, "no_repeat": 0, "garbled_repeat": 0,
              "duplicate_lines": 0, "masked_messages": 0}
    max_len = 0
    seen_lines: set[int] = set()
    alert_labels: dict[str, int] = {}

    canonicalise_cache: dict[str, int] = {}
    started = time.time()
    with RAW_LOG.open("r", encoding="utf-8", errors="replace", newline="") as fh:
        for line in fh:
            if sample is not None and counts["lines"] >= sample:
                break
            counts["lines"] += 1
            if counts["lines"] % 500_000 == 0:
                print(f"  {counts['lines']:,} lines", file=sys.stderr)
            counts["non_ascii"] += line.isascii() is False
            text = line.rstrip("\n")
            digest = hash(text)
            if digest in seen_lines:
                counts["duplicate_lines"] += 1
            seen_lines.add(digest)

            parts = text.split()
            if len(parts) < 9:
                counts["malformed"] += 1
                continue
            label, epoch_s, _date, node, stamp = parts[:5]
            type_index = -1
            for index in range(5, min(10, len(parts) - 2)):
                if parts[index] in KNOWN_TYPES and parts[index + 1] in KNOWN_COMPONENTS \
                        and parts[index + 2] in KNOWN_LEVELS:
                    type_index = index
                    break
            if type_index == -1 or len(parts) <= type_index + 2:
                counts["malformed"] += 1
                continue

            has_repeat = parts[5] == node and type_index == 6
            if not has_repeat:
                if type_index == 5:
                    counts["no_repeat"] += 1
                elif type_index == 6:
                    counts["garbled_repeat"] += 1
                else:
                    counts["malformed"] += 1
                    continue

            message = " ".join(parts[type_index + 3:])
            if not message:
                counts["empty_message"] += 1
            max_len = max(max_len, len(text))
            template_id = canonicalise_cache.get(message)
            if template_id is None:
                canonical = canonicalise(message)
                template_id = enc("templates", canonical)
                canonicalise_cache[message] = template_id
                template_sample.setdefault(template_id, message[:300])
            if template_sample.get(template_id) != message[:300]:
                counts["masked_messages"] += 1

            epoch = int(epoch_s)
            micro = int(stamp[20:26]) if len(stamp) >= 26 else 0
            ts_us = epoch * 1_000_000 + micro
            template_first.setdefault(template_id, ts_us)

            columns["label"].append(enc("label", label))
            columns["epoch"].append(epoch)
            columns["ts_us"].append(ts_us)
            columns["node"].append(enc("node", node))
            columns["type"].append(enc("type", parts[type_index]))
            columns["component"].append(enc("component", parts[type_index + 1]))
            columns["level"].append(enc("level", parts[type_index + 2]))
            columns["repeat"].append(has_repeat)
            columns["msg_len"].append(len(message))
            columns["template"].append(template_id)
            columns["alert"].append(label != "-")
            counts["parsed"] += 1
            alert_labels[label] = alert_labels.get(label, 0) + 1

    frame = pd.DataFrame({
        "label": np.array(columns["label"], dtype=np.int8),
        "epoch": np.array(columns["epoch"], dtype=np.int64),
        "ts_us": np.array(columns["ts_us"], dtype=np.int64),
        "node": np.array(columns["node"], dtype=np.int32),
        "type": np.array(columns["type"], dtype=np.int8),
        "component": np.array(columns["component"], dtype=np.int8),
        "level": np.array(columns["level"], dtype=np.int8),
        "repeat": np.array(columns["repeat"], dtype=bool),
        "msg_len": np.array(columns["msg_len"], dtype=np.int32),
        "template": np.array(columns["template"], dtype=np.int32),
        "alert": np.array(columns["alert"], dtype=bool),
    })
    frame.to_parquet(out, index=False)

    templates = enc.values["templates"]
    template_counts = frame["template"].value_counts()
    rows = [{"template_id": int(tid), "count": int(n),
             "first_seen_us": template_first.get(int(tid)),
             "sample": template_sample.get(int(tid), "")}
            for tid, n in template_counts.items()]
    pd.DataFrame(rows).sort_values("count", ascending=False).to_csv(templates_path, index=False)

    dicts = {
        "fields": enc.values,
        "label_counts": alert_labels,
        "summary": {**counts, "max_line_length": max_len,
                    "unique_exact_messages": len(canonicalise_cache),
                    "unique_templates": len(templates),
                    "duration_seconds": round(time.time() - started, 2)},
    }
    dict_path.write_text(json.dumps(dicts, indent=1), encoding="utf-8")
    summary_path.write_text(json.dumps(dicts["summary"], indent=2), encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)}: {counts['parsed']:,} parsed, "
          f"{len(templates):,} templates, {time.time() - started:.1f}s")
    return out


def load(sample: bool) -> tuple[pd.DataFrame, dict]:
    suffix = "_sample" if sample else ""
    frame = pd.read_parquet(INTERIM / f"e1_events{suffix}.parquet")
    dicts = json.loads((INTERIM / f"e1_dicts{suffix}.json").read_text(encoding="utf-8"))
    return frame, dicts


def save(table: pd.DataFrame, name: str, sample: bool, index: bool = False) -> Path:
    TABLES.mkdir(parents=True, exist_ok=True)
    path = TABLES / f"{name}{'_sample' if sample else ''}.csv"
    table.to_csv(path, index=index)
    print(f"  {path.relative_to(ROOT)}")
    return path


def figure(name: str, sample: bool) -> Path:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    FIGURES.mkdir(parents=True, exist_ok=True)
    path = FIGURES / f"{name}{'_sample' if sample else ''}.png"
    plt.tight_layout()
    plt.savefig(path, dpi=120)
    plt.close()
    print(f"  {path.relative_to(ROOT)}")
    return path


def decode(frame: pd.DataFrame, dicts: dict, field: str) -> pd.Series:
    values = dicts["fields"][field]
    return pd.Series(np.asarray(values, dtype=object)[frame[field].to_numpy()], index=frame.index)


def analyse_1_time(frame: pd.DataFrame, dicts: dict, sample: bool, out: dict) -> None:
    import matplotlib.pyplot as plt
    day = pd.to_datetime(frame["epoch"], unit="s", utc=True).dt.date
    daily = pd.DataFrame({"day": day, "alert": frame["alert"]})
    per_day = daily.groupby("day", observed=True)["alert"].agg(["size", "sum"])
    per_day.columns = ["lines", "alerts"]
    save(per_day.reset_index(), "e1_01_daily_volume", sample)

    ts = np.sort(frame["ts_us"].to_numpy())
    gaps = np.diff(ts) / 1_000_000.0
    out["1_time"] = {
        "days": int(len(per_day)),
        "first": str(pd.to_datetime(ts[0], unit="us", utc=True)),
        "last": str(pd.to_datetime(ts[-1], unit="us", utc=True)),
        "gap_p50_s": float(np.percentile(gaps, 50)),
        "gap_p99_s": float(np.percentile(gaps, 99)),
        "gap_max_s": float(gaps.max()),
        "gaps_over_60s": int((gaps > 60).sum()),
        "gaps_over_3600s": int((gaps > 3600).sum()),
        "hours_in_gaps_over_60s": round(float(gaps[gaps > 60].sum() / 3600), 1),
        "quiet_days": int((per_day["lines"] == 0).sum()),
    }
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(pd.to_datetime(per_day.index), per_day["lines"], lw=0.8, label="lines")
    ax.plot(pd.to_datetime(per_day.index), per_day["alerts"], lw=0.8, label="alerts")
    ax.set_yscale("log")
    ax.set_title("E1.1 daily volume")
    ax.legend()
    figure("e1_01_daily_volume", sample)


def analyse_2_dirty(frame: pd.DataFrame, dicts: dict, sample: bool, out: dict) -> None:
    summary = dict(dicts["summary"])
    node = decode(frame, dicts, "node")
    node_counts = node.value_counts()
    summary["node_dash"] = int(node_counts.get("-", 0))
    summary["node_unknown_location"] = int(node_counts.get("UNKNOWN_LOCATION", 0))
    summary["distinct_nodes"] = int(node_counts.size)
    summary["distinct_types"] = int(len(dicts["fields"]["type"]))
    summary["distinct_components"] = int(len(dicts["fields"]["component"]))
    summary["distinct_levels"] = int(len(dicts["fields"]["level"]))
    out["2_dirty"] = summary
    save(pd.DataFrame([{"metric": k, "value": v} for k, v in summary.items()]),
         "e1_02_dirty_data", sample)


def analyse_3_labels(frame: pd.DataFrame, dicts: dict, sample: bool, out: dict) -> None:
    import matplotlib.pyplot as plt
    alerts = frame[frame["alert"]]
    tag = decode(alerts, dicts, "label")
    counts = tag.value_counts()
    table = counts.rename_axis("tag").reset_index(name="count")
    table["share"] = (table["count"] / table["count"].sum()).round(6)
    save(table, "e1_03_alert_tags", sample)

    level = decode(frame, dicts, "level")
    raw = pd.crosstab(level, frame["alert"])
    cross = raw.div(raw.sum(axis=1), axis=0).rename(
        columns={False: "share_non_alert", True: "share_alert"})
    cross["alert_lines"] = raw.get(True, 0)
    cross["non_alert_lines"] = raw.get(False, 0)
    save(cross.reset_index(), "e1_03_level_vs_alert", sample)

    is_alert_share = float(frame["alert"].mean())
    out["3_labels"] = {
        "alert_rate": round(is_alert_share, 6),
        "tags": int(len(counts)),
        "tags_under_10": int((counts < 10).sum()),
        "tags_under_100": int((counts < 100).sum()),
        "tags_under_1000": int((counts < 1000).sum()),
        "top_tag": counts.index[0],
        "top_tag_share": round(float(counts.iloc[0] / counts.sum()), 4),
        "top5_share": round(float(counts.iloc[:5].sum() / counts.sum()), 4),
        "level_alert_rate": {str(k): round(float(v), 4) for k, v in cross["share_alert"].items()},
        "level_alert_lines": {str(k): int(v) for k, v in cross["alert_lines"].items()},
    }
    fig, ax = plt.subplots(figsize=(11, 4))
    ax.bar(counts.index, counts.values)
    ax.set_yscale("log")
    ax.tick_params(axis="x", rotation=90)
    ax.set_title("E1.3 alert tag frequency (log)")
    figure("e1_03_alert_tags", sample)


def analyse_4_bursts(frame: pd.DataFrame, dicts: dict, sample: bool, out: dict) -> None:
    import matplotlib.pyplot as plt
    ts = np.sort(frame.loc[frame["alert"], "ts_us"].to_numpy()) / 1_000_000.0
    gaps = np.diff(ts)
    rows = []
    for threshold in (1, 10, 60, 300, 3600):
        new_burst = np.concatenate([[True], gaps > threshold])
        burst_id = np.cumsum(new_burst)
        sizes = np.bincount(burst_id)
        rows.append({"burst_gap_s": threshold, "bursts": int(len(sizes)),
                     "mean_size": round(float(sizes.mean()), 2),
                     "median_size": float(np.median(sizes)),
                     "max_size": int(sizes.max()),
                     "alerts_in_multi_bursts": round(float(sizes[sizes > 1].sum() / sizes.sum()), 4)})
    table = pd.DataFrame(rows)
    save(table, "e1_04_burstiness", sample)
    out["4_bursts"] = {f"gap_{t}s": {k: v for k, v in row.items() if k != "burst_gap_s"}
                       for t, row in zip((1, 10, 60, 300, 3600), rows)}
    out["4_bursts"]["inter_alert_gap_median_s"] = float(np.median(gaps))
    out["4_bursts"]["inter_alert_gap_p90_s"] = float(np.percentile(gaps, 90))
    fig, ax = plt.subplots(figsize=(8, 4))
    bins = np.logspace(-3, np.log10(max(gaps.max(), 2)), 60)
    ax.hist(gaps[gaps > 0], bins=bins)
    ax.set_xscale("log")
    ax.set_xlabel("seconds between consecutive alerts")
    ax.set_ylabel("count")
    ax.set_title("E1.4 alert inter-arrival gaps")
    figure("e1_04_alert_gaps", sample)


def analyse_5_composition(frame: pd.DataFrame, dicts: dict, sample: bool, out: dict) -> None:
    import matplotlib.pyplot as plt
    alerts = frame[frame["alert"]]
    month = pd.to_datetime(alerts["epoch"], unit="s", utc=True).dt.strftime("%Y-%m")
    per_month = month.value_counts().sort_index()
    save(per_month.rename_axis("month").reset_index(name="alerts"), "e1_05_alert_months", sample)

    node = decode(alerts, dicts, "node")
    top_nodes = node.value_counts().head(20)
    save(top_nodes.rename_axis("node").reset_index(name="alerts"), "e1_05_alert_nodes_top20", sample)

    component = decode(alerts, dicts, "component")
    per_component = component.value_counts()
    save(per_component.rename_axis("component").reset_index(name="alerts"),
         "e1_05_alert_components", sample)

    out["5_composition"] = {
        "months": int(len(per_month)),
        "busiest_month": str(per_month.idxmax()),
        "busiest_month_alerts": int(per_month.max()),
        "quietest_month": str(per_month.idxmin()),
        "quietest_month_alerts": int(per_month.min()),
        "distinct_alert_nodes": int(node.nunique()),
        "top10_node_share": round(float(top_nodes.head(10).sum() / len(alerts)), 4),
        "top_node": str(top_nodes.index[0]),
        "top_node_alerts": int(top_nodes.iloc[0]),
        "component_shares": {str(k): round(float(v) / len(alerts), 4)
                             for k, v in per_component.head(6).items()},
        "component_counts": {str(k): int(v) for k, v in per_component.head(6).items()},
    }
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(pd.to_datetime(per_month.index), per_month.values, marker="o", ms=3)
    ax.set_title("E1.5 alerts per month")
    figure("e1_05_alert_months", sample)


def analyse_6_messages(frame: pd.DataFrame, dicts: dict, sample: bool, out: dict) -> None:
    summary = dicts["summary"]
    lengths = frame["msg_len"].to_numpy()
    templates = pd.read_csv(TABLES / f"e1_templates{'_sample' if sample else ''}.csv")
    save(templates.head(20), "e1_06_top_templates", sample)
    out["6_messages"] = {
        "unique_exact_messages": int(summary["unique_exact_messages"]),
        "unique_templates_provisional": int(summary["unique_templates"]),
        "compression_ratio": round(summary["unique_exact_messages"] / max(summary["unique_templates"], 1), 2),
        "lines_masked": int(summary["masked_messages"]),
        "lines_masked_share": round(summary["masked_messages"] / max(summary["parsed"], 1), 4),
        "msg_len_mean": round(float(lengths.mean()), 1),
        "msg_len_p50": int(np.percentile(lengths, 50)),
        "msg_len_p90": int(np.percentile(lengths, 90)),
        "msg_len_p99": int(np.percentile(lengths, 99)),
        "msg_len_max": int(lengths.max()),
        "empty_messages": int(summary["empty_message"]),
    }


def analyse_7_drift(frame: pd.DataFrame, dicts: dict, sample: bool, out: dict) -> None:
    import matplotlib.pyplot as plt
    templates = pd.read_csv(TABLES / f"e1_templates{'_sample' if sample else ''}.csv")
    first = pd.to_datetime(templates["first_seen_us"], unit="us", utc=True)
    start = pd.to_datetime(frame["epoch"].min(), unit="s", utc=True)
    week = ((first - start).dt.days // 7).astype(int)
    new_per_week = week.value_counts().sort_index()

    # event volume per week and share of events whose template was first seen
    # in that same week
    event_week = ((pd.to_datetime(frame["epoch"], unit="s", utc=True) - start).dt.days // 7).astype(int)
    counts_per_week = event_week.value_counts().sort_index()
    first_week = dict(zip(templates["template_id"], week))
    template_week = frame["template"].map(first_week)
    same_week = (template_week == event_week).groupby(event_week).mean()

    table = pd.DataFrame({
        "week": new_per_week.index,
        "new_templates": new_per_week.values,
    }).set_index("week")
    table["events"] = counts_per_week.reindex(table.index).fillna(0).astype(int)
    table["novelty_share"] = same_week.reindex(table.index).round(4)
    save(table.reset_index(), "e1_07_drift", sample)

    first_week_mask = week == 0
    out["7_drift"] = {
        "weeks": int(week.max() + 1),
        "templates_first_week": int(first_week_mask.sum()),
        "templates_after_day_30": int((week >= 5).sum()),
        "templates_after_day_90": int((week >= 13).sum()),
        "share_lines_from_first_week_templates": round(
            float(frame["template"].map(dict(zip(templates["template_id"], first_week_mask))).mean()), 4),
        "novelty_share_first_week": round(float(same_week.iloc[0]), 4),
        "novelty_share_last_week": round(float(same_week.iloc[-1]), 4),
    }
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(table.index, table["new_templates"], label="new templates")
    ax.set_title("E1.7 template novelty per week")
    figure("e1_07_drift", sample)


def analyse_8_windows(frame: pd.DataFrame, dicts: dict, sample: bool, out: dict) -> None:
    alert = frame["alert"].to_numpy()
    cumulative = np.concatenate([[0], np.cumsum(alert)])
    n = len(alert)
    rows = []
    for size in (10, 30, 60, 120, 240):
        for step in sorted({max(1, size // 2), size}):
            if n <= size:
                continue
            starts = np.arange(0, n - size + 1, step)
            alert_counts = cumulative[starts + size] - cumulative[starts]
            rows.append({
                "size_events": size, "step_events": step,
                "windows": int(len(starts)),
                "overlap_ratio": round(1 - step / size, 3),
                "share_with_alert": round(float((alert_counts > 0).mean()), 4),
                "share_mixed_label": round(float(((alert_counts > 0) & (alert_counts < size)).mean()), 4),
                "share_all_alert": round(float((alert_counts == size).mean()), 4),
            })
    table = pd.DataFrame(rows)
    save(table, "e1_08_window_evidence", sample)
    out["8_windows"] = table.to_dict(orient="records")


def analyse_9_prealert(frame: pd.DataFrame, dicts: dict, sample: bool, out: dict) -> None:
    ts = np.sort(frame.loc[frame["alert"], "ts_us"].to_numpy())
    rows = []
    for horizon_s in (60, 300, 900, 3600):
        horizon = horizon_s * 1_000_000
        left = np.searchsorted(ts, ts - horizon, side="left")
        earlier = np.arange(len(ts)) - left
        rows.append({
            "horizon_s": horizon_s,
            "share_alerts_with_earlier_alert": round(float((earlier > 0).mean()), 4),
            "mean_earlier_alerts": round(float(earlier.mean()), 2),
            "p90_earlier_alerts": int(np.percentile(earlier, 90)),
        })
    table = pd.DataFrame(rows)
    save(table, "e1_09_prealert_overlap", sample)
    out["9_prealert"] = table.to_dict(orient="records")


def analyse_10_patterns(frame: pd.DataFrame, dicts: dict, sample: bool, out: dict) -> None:
    templates = pd.read_csv(TABLES / f"e1_templates{'_sample' if sample else ''}.csv")
    top = templates.head(20)
    ids = top["template_id"].to_numpy()
    index = {int(t): i for i, t in enumerate(ids)}

    minute = (frame["ts_us"].to_numpy() // 60_000_000)
    template = frame["template"].to_numpy()
    alert = frame["alert"].to_numpy()
    keep = np.isin(template, ids)
    minute_sel, template_sel, alert_sel = minute[keep], template[keep], alert[keep]

    pairs = pd.DataFrame({
        "minute": minute_sel,
        "col": np.array([index[int(t)] for t in template_sel], dtype=np.int16),
        "alert": alert_sel,
    })
    presence = pd.crosstab(pairs["minute"], pairs["col"]).reindex(
        columns=range(len(ids)), fill_value=0)
    matrix = (presence.to_numpy() > 0).astype(np.float64)
    co = matrix.T @ matrix
    n_minutes = matrix.shape[0]
    base = np.diag(co) / n_minutes
    lift = np.divide(co / n_minutes, np.outer(base, base), out=np.zeros_like(co), where=np.outer(base, base) > 0)

    rate = pd.Series(alert_sel).groupby(pairs["col"]).mean()
    rows = []
    for i, tid in enumerate(ids):
        partners = np.argsort(co[i])[::-1]
        partner = next((j for j in partners if j != i and co[i, j] > 0), None)
        rows.append({
            "template_id": int(tid),
            "count": int(top["count"].iloc[i]),
            "alert_rate": round(float(rate.get(i, float("nan"))), 4),
            "minutes_present": int(co[i, i]),
            "support_minutes": round(float(co[i, i] / n_minutes), 4),
            "best_partner": int(ids[partner]) if partner is not None else None,
            "best_pair_minutes": int(co[i, partner]) if partner is not None else 0,
            "pair_lift": round(float(lift[i, partner]), 2) if partner is not None else None,
        })
    table = pd.DataFrame(rows, columns=["template_id", "count", "alert_rate", "minutes_present",
                                        "support_minutes", "best_partner", "best_pair_minutes", "pair_lift"])
    save(table, "e1_10_pattern_viability", sample)
    out["10_patterns"] = rows


ANALYSES = {1: analyse_1_time, 2: analyse_2_dirty, 3: analyse_3_labels, 4: analyse_4_bursts,
            5: analyse_5_composition, 6: analyse_6_messages, 7: analyse_7_drift,
            8: analyse_8_windows, 9: analyse_9_prealert, 10: analyse_10_patterns}


def analyse(sample: bool, only: list[int] | None) -> None:
    if sample:
        import matplotlib
        matplotlib.use("Agg")
    frame, dicts = load(sample)
    out: dict = {}
    selected = only or list(ANALYSES)
    for number in selected:
        print(f"analysis {number}")
        ANALYSES[number](frame, dicts, sample, out)

    findings_path = TABLES / f"e1_findings{'_sample' if sample else ''}.json"
    existing = {}
    if findings_path.exists() and only:
        existing = json.loads(findings_path.read_text(encoding="utf-8"))
    existing.update(out)
    findings_path.write_text(json.dumps(existing, indent=2, default=str), encoding="utf-8")
    print(f"wrote {findings_path.relative_to(ROOT)}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p_prep = sub.add_parser("prep")
    p_prep.add_argument("--sample", type=int, nargs="?", const=200_000, default=None)
    p_prep.add_argument("--force", action="store_true")
    p_analyse = sub.add_parser("analyse")
    p_analyse.add_argument("--sample", action="store_true")
    p_analyse.add_argument("--only", type=int, nargs="+", default=None, choices=range(1, 11))
    p_all = sub.add_parser("all")
    p_all.add_argument("--sample", type=int, nargs="?", const=200_000, default=None)
    p_all.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)

    np.random.seed(SEED)
    pd.set_option("display.width", 160)

    if args.command == "prep":
        prep(args.sample, args.force)
    elif args.command == "analyse":
        analyse(args.sample, args.only)
    else:
        prep(args.sample, args.force)
        analyse(args.sample is not None, None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
