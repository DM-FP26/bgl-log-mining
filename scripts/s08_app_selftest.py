"""S08 self-test: run full inference on every demo sample using committed artifacts only."""
from __future__ import annotations

import argparse
import json
import sys

from bgllog.infer import analyze, load_artifacts
from bgllog.io import REPO_ROOT, load_config


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/default.yaml")
    parser.add_argument("--sample", action="store_true", help="check only the first two demo samples")
    args = parser.parse_args()
    artifacts = load_artifacts(config=load_config(args.config))
    n_templates = len(artifacts.miner.drain.clusters)
    demo = json.loads((REPO_ROOT / "artifacts" / "demo_samples.json").read_text(encoding="utf-8"))
    samples = demo["samples"][:2] if args.sample else demo["samples"]
    failures = []
    for sample in samples:
        try:
            result = analyze("\n".join(sample["lines"]), artifacts)
        except Exception as error:  # report every failing sample, then exit non-zero
            failures.append(f"window {sample['window_id']}: {error}")
            continue
        cluster = result["windows"][0]["cluster"]
        same = sum(int(a) == b for a, b in zip(result["tokens"], sample["tokens"]))
        print(f"window {sample['window_id']}: cluster {cluster} (expected {sample['cluster']}), "
              f"tokens {same}/{len(sample['tokens'])}, alert tag {sample['alert_tag']}")
        if cluster != sample["cluster"] or same != len(sample["tokens"]):
            failures.append(f"window {sample['window_id']}: result differs from the offline pipeline")
    if len(artifacts.miner.drain.clusters) != n_templates:
        failures.append("Drain3 template count changed during inference")
    for failure in failures:
        print("FAIL", failure, file=sys.stderr)
    print("selftest", "FAILED" if failures else "passed", f"({len(samples)} samples)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
