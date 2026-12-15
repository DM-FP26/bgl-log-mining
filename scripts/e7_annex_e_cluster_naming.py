#!/usr/bin/env python3
"""E7 annex E - post-hoc cluster naming (exploratory interpretation layer).

Reads ONLY committed artifacts: the official E5 cluster profiles
(reports/tables/e5_cluster_profiles.csv) and Scenario D's cluster table
(reports/tables/e7_annex_d_clusters.csv, gru64_d_fixed / D_test). No
refitting, no re-clustering, no reading of windows or labels, no new
experiments. The official test split is not re-read; naming works on the
already-computed official cluster statistics, as authorised by the annex
brief (docs/decisions, memo 2026-12-14 scenario D series note).

Two name layers per cluster, both kept in the output:
  draft_name  - mechanical, from the decision hierarchy in the annex brief
  human_name  - semantic label, LLM-assisted, human-audited before commit
Every row ships its evidence (size, alert rate, UNK share, top templates,
dominant tag + share) so each name is checkable against its receipts.

Deviation from the brief, documented: the official E5 profiles do not
persist a dominant-tag share, so the ">60% tag" rule cannot run there;
the draft hierarchy for the official map uses UNK share, alert rate, and
the top dominant tag as stored. Scenario D has the share and uses the
full rule.

Outputs:
    reports/tables/e_annex_official_cluster_names.csv
    reports/tables/e_annex_scenarioD_cluster_names.csv
    reports/tables/e_annex_e_summary.json
    docs/decisions/MEMO-2026-12-15-cluster-naming.md

Usage:
    python scripts/e7_annex_e_cluster_naming.py
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
MEMO = ROOT / "docs" / "decisions" / "MEMO-2026-12-15-cluster-naming.md"

# ---------------------------------------------------------------- human names
# LLM-assisted semantic labels, human-audited. Keyed by cluster id.
# rationale cites only fields present in the committed source rows.

OFFICIAL_NAMES = {
    0: ("Kernel Muttering", "top templates are iar/dear register dumps and <EMPTY>; 0% alert windows"),
    1: ("Ghost Neighborhood", "empty on test (0 windows)"),
    2: ("Ghost Neighborhood", "empty on test (0 windows)"),
    3: ("Correctable-Hardware Noise", "CE sym + DDR 'detected and corrected' templates; 2.9% alert windows"),
    4: ("Ghost Neighborhood", "empty on test (0 windows)"),
    5: ("Ghost Neighborhood", "empty on test (0 windows)"),
    6: ("FPU Alignment Spam", "floating point alignment exceptions dominate; 0% alert windows"),
    7: ("Debugger Death", "ciod pollControlDescriptors 'debugger died' + <EMPTY>; 10.1% alert windows"),
    8: ("The Drift Blob", "97.7% UNK events; rts 'kernel terminated' + future-vocabulary soup; 68.6% of test windows"),
    9: ("Ghost Neighborhood", "empty on test (0 windows)"),
    10: ("Node-Card Health Broadcast", "'Node card status: no ALERTs are active' templates; 18.5% alert windows"),
    11: ("Ghost Neighborhood", "empty on test (0 windows)"),
    12: ("Planned Maintenance", "PrepareForService LinkCard shutdowns; 0% alerts; 19 windows"),
    13: ("Self-Healing Memory", "instruction cache parity + DDR errors 'detected and corrected'; 0.35% alerts"),
    14: ("Power Miscellany", "power module not accessible + Ido packet timeout; 2 windows"),
}

D_NAMES = {
    0: ("Kernel Response, Mixed", "KERNRTSP share 0.55, no majority; 6.6% alert windows"),
    1: ("DTLB Error Background", "KERNDTLB share 0.93; 0.01% UNK; only 0.8% alert windows - the silent storm"),
    2: ("App-Severity Events", "APPSSEV share 1.00; 0.7% alert windows"),
    3: ("Silent Background", "no alert tags; 0% alert windows; 1,738 windows"),
    4: ("Machine-Check Haze", "KERNMC share 0.44, weak majority; 3.6% alert windows"),
    5: ("Silent Background", "no alert tags; 0% alert windows"),
    6: ("Service Unavailable", "APPUNAV share 0.83; 1.3% alert windows"),
    7: ("DTLB Alert Storm", "KERNDTLB share 1.00; 92.3% of windows are alert windows"),
    8: ("Kernel Terminations", "KERNTERM share 0.75; 1.0% alert windows"),
    9: ("Kernel Response, Quiet", "KERNRTSP share 0.50; 0.6% alert windows"),
    10: ("Storage Alert Cluster", "KERNSTOR share 1.00; 95.8% alert windows"),
    11: ("App-Severity Mixed", "APPSSEV share 0.50, no majority; 17.4% alert windows"),
    12: ("Maintenance Notices", "KERNMNTF share 0.57; 16.9% alert windows"),
    13: ("Storage Warnings", "KERNSTOR share 0.95; 18.4% alert windows"),
    14: ("Read Errors", "APPREAD share 0.96; 19.2% alert windows"),
}


def draft_official(row) -> str:
    """Mechanical hierarchy, official variant (no tag share persisted)."""
    if row["windows"] == 0:
        return "Empty on test"
    if row["unk_share"] > 0.50:
        return f"UNK-Dominant ({row['unk_share']:.1%})"
    tags = [] if pd.isna(row["dominant_tags"]) else [t.strip() for t in str(row["dominant_tags"]).split("|")]
    if row["alert_rate"] < 0.02 and not tags:
        return "Background Noise"
    if tags:
        return f"{tags[0]} Cluster"
    return "Background Noise" if row["alert_rate"] < 0.02 else "Mixed Traffic"


def draft_d(row) -> str:
    """Mechanical hierarchy per the annex brief (tag share available)."""
    if row["unk_event_share"] > 0.50:
        return f"UNK-Dominant ({row['unk_event_share']:.1%})"
    share = row["dominant_tag_share"]
    if pd.notna(share) and share > 0.60:
        kind = "ALERT Cluster" if row["alert_window_rate"] > 0.50 else "Cluster"
        return f"{row['dominant_tag']} {kind}"
    if pd.isna(row["dominant_tag"]) or row["dominant_tag"] == "":
        return "Background Noise" if row["alert_window_rate"] < 0.02 else "Mixed Traffic"
    return "Mixed Traffic"


def main() -> int:
    official = pd.read_csv(TABLES / "e5_cluster_profiles.csv")
    d_clusters = pd.read_csv(TABLES / "e7_annex_d_clusters.csv")
    d = d_clusters[(d_clusters["model_id"] == "gru64_d_fixed")
                   & (d_clusters["split"] == "D_test")].reset_index(drop=True)

    off_rows = []
    for _, r in official.iterrows():
        cid = int(r["cluster"])
        name, why = OFFICIAL_NAMES[cid]
        off_rows.append({
            "exploratory": True, "cluster": cid, "windows": int(r["windows"]),
            "alert_rate": None if pd.isna(r["alert_rate"]) else float(r["alert_rate"]),
            "unk_share": None if pd.isna(r["unk_share"]) else float(r["unk_share"]),
            "top_templates": "" if pd.isna(r["top_templates"]) else r["top_templates"],
            "dominant_tags": "" if pd.isna(r["dominant_tags"]) else r["dominant_tags"],
            "draft_name": draft_official(r), "human_name": name, "rationale": why,
        })
    off = pd.DataFrame(off_rows)
    off.to_csv(TABLES / "e_annex_official_cluster_names.csv", index=False)

    d_rows = []
    for _, r in d.iterrows():
        cid = int(r["cluster"])
        name, why = D_NAMES[cid]
        d_rows.append({
            "exploratory": True, "model_id": "gru64_d_fixed", "k": 15, "cluster": cid,
            "windows": int(r["windows"]),
            "alert_window_rate": float(r["alert_window_rate"]),
            "unk_event_share": float(r["unk_event_share"]),
            "dominant_tag": "" if pd.isna(r["dominant_tag"]) else r["dominant_tag"],
            "dominant_tag_share": None if pd.isna(r["dominant_tag_share"]) else float(r["dominant_tag_share"]),
            "draft_name": draft_d(r), "human_name": name, "rationale": why,
        })
    dnames = pd.DataFrame(d_rows)
    dnames.to_csv(TABLES / "e_annex_scenarioD_cluster_names.csv", index=False)

    off_total = int(off["windows"].sum())
    d_total = int(dnames["windows"].sum())
    aggregate = {
        "cluster_ids_comparable": False,
        "id_note": ("cluster numbers are arbitrary k-means labels; official id N and "
                    "D id N are unrelated neighborhoods, so the maps are presented "
                    "separately, never row-paired"),
        "official": {
            "windows": off_total,
            "empty_clusters": int((off["windows"] == 0).sum()),
            "largest_cluster_window_share": round(float(off["windows"].max() / off_total), 4),
            "max_unk_share": round(float(off["unk_share"].max()), 4),
            "clusters_above_60pct_alert": int((off["alert_rate"] > 0.60).sum()),
        },
        "scenario_d": {
            "windows": d_total,
            "empty_clusters": 0,
            "largest_cluster_window_share": round(float(dnames["windows"].max() / d_total), 4),
            "max_unk_share": round(float(dnames["unk_event_share"].max()), 4),
            "clusters_above_60pct_alert": int((dnames["alert_window_rate"] > 0.60).sum()),
        },
    }

    summary = {
        "stage": "E7-annex-E",
        "label": "exploratory",
        "kind": "interpretation layer; no new experiment",
        "refit_or_recluster": False,
        "official_test_split_reread": False,
        "names_modified_official_numbers": False,
        "provenance": ("draft names mechanical (hierarchy from the annex brief); "
                       "human names LLM-assisted, human-audited before commit"),
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "official_source": "reports/tables/e5_cluster_profiles.csv",
        "d_source": "reports/tables/e7_annex_d_clusters.csv (gru64_d_fixed, D_test)",
        "k_note": ("the D map shown is D's matched k=15 (d_fixed); D's own "
                   "silhouette-selected k=20 differs only marginally "
                   "(tag NMI 0.7521 vs 0.7322)"),
        "official": off_rows,
        "scenario_d": d_rows,
        "aggregate_contrast": aggregate,
        "punchline": (f"official map: {aggregate['official']['empty_clusters']} of 15 "
                      "empty, one blob holds 68.6% of windows at "
                      "97.7% UNK - grouped by unknownness, not meaning. D map at the "
                      "same k: zero empty, max UNK under 4%, tag-majority names, two "
                      "clusters at 92-96% alert windows - grouped by failure type. "
                      "Same algorithm, same k, only the split changed. Cluster ids "
                      "across the two maps are unrelated."),
        "tables": ["reports/tables/e_annex_official_cluster_names.csv",
                   "reports/tables/e_annex_scenarioD_cluster_names.csv"],
    }
    (TABLES / "e_annex_e_summary.json").write_text(json.dumps(summary, indent=2),
                                                   encoding="utf-8")

    lines = [
        "# MEMO 2026-12-15 - Annex E: post-hoc cluster naming (exploratory)",
        "",
        "Status: **exploratory interpretation layer**. Not a new result, not a stage.",
        "Names are post-hoc descriptions; they are never ground-truth labels and are",
        "never fed back into training or selection.",
        "",
        "## Constraints honoured",
        "",
        "- No refitting, no re-clustering, no metric changes; only committed tables read.",
        "- The official locked test split was not re-read; naming uses the already",
        "  computed official cluster profiles (`e5_cluster_profiles.csv`).",
        "- `reports/results.json` official sections, `DECISION-LOG.md`, and the E5 test",
        "  lock are untouched by this script.",
        "- Provenance: draft names from the mechanical hierarchy in the annex brief;",
        "  human names LLM-assisted and human-audited before commit.",
        "- Deviation, documented: official profiles do not persist a dominant-tag",
        "  share, so the '>60% tag' rule runs only on the Scenario D table.",
        "",
        "Cluster ids are **not** comparable between the two maps: k-means labels are",
        "arbitrary per run, so official cluster N and D cluster N are unrelated",
        "neighborhoods. The maps are therefore listed separately.",
        "",
        "## Official chronological map (E5 test, k=15)",
        "",
        "| cluster | windows | alert rate | UNK% | draft name | human name |",
        "|---|---:|---:|---:|---|---|",
    ]
    for r in off_rows:
        ar = "-" if r["alert_rate"] is None else f"{r['alert_rate']:.1%}"
        uks = "-" if r["unk_share"] is None else f"{r['unk_share']:.1%}"
        lines.append(f"| {r['cluster']} | {r['windows']:,} | {ar} | {uks} "
                     f"| {r['draft_name']} | {r['human_name']} |")
    lines += [
        "",
        "## Scenario D shuffled map (matched k=15, D_test; D's selected k=20 changes",
        "nothing material - tag NMI 0.7521 vs 0.7322)",
        "",
        "| cluster | windows | alert-window rate | UNK% | dominant tag (share) | draft name | human name |",
        "|---|---:|---:|---:|---|---|---|",
    ]
    for r in d_rows:
        tag = r["dominant_tag"] or "none"
        sh = "-" if r["dominant_tag_share"] is None else f"{r['dominant_tag_share']:.2f}"
        lines.append(f"| {r['cluster']} | {r['windows']:,} | {r['alert_window_rate']:.1%} "
                     f"| {r['unk_event_share']:.1%} | {tag} ({sh}) | {r['draft_name']} "
                     f"| {r['human_name']} |")
    agg_o, agg_d = aggregate["official"], aggregate["scenario_d"]
    lines += [
        "",
        "## Aggregate contrast (the honest slide number)",
        "",
        "| measure | official (chronological) | scenario D (shuffled) |",
        "|---|---:|---:|",
        f"| empty clusters | {agg_o['empty_clusters']} of 15 "
        f"| {agg_d['empty_clusters']} of 15 |",
        f"| largest cluster, share of windows | {agg_o['largest_cluster_window_share']:.1%} "
        f"| {agg_d['largest_cluster_window_share']:.1%} |",
        f"| max cluster UNK share | {agg_o['max_unk_share']:.1%} "
        f"| {agg_d['max_unk_share']:.1%} |",
        f"| clusters above 60% alert windows | {agg_o['clusters_above_60pct_alert']} "
        f"| {agg_d['clusters_above_60pct_alert']} |",
        "",
        "## Reading",
        "",
        summary["punchline"],
        "",
        "The official names are the evidence for the limitation already declared: the",
        "chronological map clusters by *vocabulary unfamiliarity* (one 68.6%-of-windows",
        "blob at 97.7% UNK) and the rest are background genres. The D names show what",
        "the same machinery finds when the future stops drifting: storage, DTLB,",
        "termination, maintenance, read-error neighborhoods - including two clusters",
        "that are 92-96% alert windows.",
        "",
        "## Files",
        "",
        "- `scripts/e7_annex_e_cluster_naming.py` (this memo's generator)",
        "- `reports/tables/e_annex_official_cluster_names.csv`",
        "- `reports/tables/e_annex_scenarioD_cluster_names.csv`",
        "- `reports/tables/e_annex_e_summary.json`",
        "",
    ]
    MEMO.write_text("\n".join(lines), encoding="utf-8")
    print(off[["cluster", "draft_name", "human_name"]].to_string(index=False))
    print(dnames[["cluster", "draft_name", "human_name"]].to_string(index=False))
    print(f"wrote memo: {MEMO.relative_to(ROOT)}")
    print("no refit, no recluster, official test split not re-read")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
