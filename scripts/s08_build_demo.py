"""S08: pick demo windows from the test split and store their raw lines (needs data/raw/BGL.log)."""
from __future__ import annotations

import argparse
import json
import sys

import numpy as np
import pandas as pd

from bgllog.infer import assign_cluster, embed, load_artifacts
from bgllog.io import REPO_ROOT, get_path, load_config, set_seed
from bgllog.parsing import read_bgl


def pick_windows(frame: pd.DataFrame, n: int) -> list[int]:
    """Row positions: walk the clusters from largest to smallest, alternating alert and non-alert."""
    chosen: list[int] = []
    order = frame["cluster"].value_counts().index
    # One alert window from each of the clusters holding the most alert windows, then normal windows.
    for cluster in frame[frame["has_alert"]]["cluster"].value_counts().index[: n // 2]:
        chosen.append(int(frame.index[(frame["cluster"] == cluster) & frame["has_alert"]][0]))
    used = set(frame.loc[chosen, "cluster"])
    for cluster in [c for c in order if c not in used] + list(order):
        if len(chosen) >= n:
            break
        found = frame.index[(frame["cluster"] == cluster) & ~frame["has_alert"]]
        found = [i for i in found if i not in chosen]
        if found:
            chosen.append(int(found[0]))
    return chosen


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/default.yaml")
    parser.add_argument("--sample", action="store_true", help="use only the first 2,000 test windows")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    cfg = load_config(args.config)
    set_seed(cfg["seed"])
    out = (REPO_ROOT / "reports" / "sample" if args.sample else REPO_ROOT / "artifacts") / "demo_samples.json"
    if out.exists() and not args.force:
        print(f"{out} exists; pass --force to rebuild")
        return 0
    artifacts = load_artifacts(config=cfg)
    limit = 2000 if args.sample else None
    meta = pd.read_parquet(get_path(cfg, "processed_dir") / "windows_meta.parquet")
    frame = meta[meta["split"] == "test"].reset_index(drop=True).iloc[:limit].copy()
    tokens = np.load(REPO_ROOT / "handoff" / "windows.npz")["X_test"][:limit]
    # Assign clusters in batches so the full test split stays cheap in memory.
    clusters = [assign_cluster(embed(tokens[i:i + 8192], artifacts), artifacts.bundle)[0]
                for i in range(0, len(tokens), 8192)]
    frame["cluster"] = np.concatenate(clusters)
    positions = pick_windows(frame, cfg["app"]["n_demo_samples"])

    wanted = {line for i in positions for line in range(frame.at[i, "start_line"], frame.at[i, "end_line"] + 1)}
    raw = {}
    for line_id, line in read_bgl(get_path(cfg, "raw_dir") / cfg["data"]["log_name"], limit=max(wanted) + 1):
        if line_id in wanted:
            raw[line_id] = line.rstrip("\r\n")
    unk_share = {int(c): float((tokens[(frame["cluster"] == c).to_numpy()] == 1).mean())
                 for c in sorted(frame["cluster"].unique())}
    samples = [{
        "window_id": int(frame.at[i, "window_id"]), "has_alert": bool(frame.at[i, "has_alert"]),
        "alert_tag": str(frame.at[i, "alert_tag"]), "cluster": int(frame.at[i, "cluster"]),
        "tokens": [int(t) for t in tokens[i]],
        "lines": [raw[line] for line in range(frame.at[i, "start_line"], frame.at[i, "end_line"] + 1)],
    } for i in positions]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"samples": samples, "cluster_unk_share": unk_share}, indent=1) + "\n",
                   encoding="utf-8")
    print(f"wrote {len(samples)} samples to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
