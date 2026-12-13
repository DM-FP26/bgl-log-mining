#!/usr/bin/env python3
"""E4 - GRU next-event training with checkpoints and resume.

Trains on the train split, selects on validation, and never reads test.
Checkpoints are written atomically every epoch, so an interrupted run can be
resumed with --resume <run_dir>.

Usage:
    python scripts/e4_train_gru.py --device cuda
    python scripts/e4_train_gru.py --device cpu --limit 20000 --epochs 3
    python scripts/e4_train_gru.py --resume artifacts/runs/e4_YYYYmmdd_HHMMSS
"""

from __future__ import annotations

import argparse
import json
import platform
import random
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch import nn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bgllog.baselines import accuracy, position_masks  # noqa: E402
from bgllog.sequence import (NextEventGRU, evaluate, load_checkpoint,  # noqa: E402
                            restore_rng, rng_state, save_checkpoint)

PROCESSED = ROOT / "data" / "processed"
TABLES = ROOT / "reports" / "tables"
RUNS = ROOT / "artifacts" / "runs"
SEED = 42


def pick_device(requested: str) -> torch.device:
    if requested == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    device = torch.device(requested)
    if device.type == "cuda" and not torch.cuda.is_available():
        raise SystemExit("cuda requested but not available")
    return device


def load_data(limit: int | None, vocab_size: int):
    X = np.load(PROCESSED / "windows_X.npy")
    meta = pd.read_parquet(PROCESSED / "windows_meta.parquet")
    split = meta["split"].to_numpy()

    def tensors(mask):
        windows = X[mask]
        if limit:
            windows = windows[:limit]
        return (torch.from_numpy(windows[:, :-1].astype(np.int64)).contiguous(),
                torch.from_numpy(windows[:, 1:].astype(np.int64)).contiguous(),
                windows)

    train_in, train_target, train_raw = tensors(split == "train")
    val_in, val_target, val_raw = tensors(split == "validation")
    return (train_in, train_target, train_raw), (val_in, val_target, val_raw)


def sha256_file(path: Path) -> str:
    import hashlib
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git_info() -> tuple[str | None, bool | None]:
    import subprocess
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                         text=True, stderr=subprocess.DEVNULL).strip()
        dirty = bool(subprocess.check_output(
            ["git", "status", "--porcelain", "--untracked-files=no"], cwd=ROOT,
            text=True, stderr=subprocess.DEVNULL).strip())
        return commit, dirty
    except Exception:
        return None, None


def env_snapshot(device: torch.device) -> dict:
    data_hashes = {name: sha256_file(PROCESSED / name) for name in
                   ("windows_X.npy", "windows_meta.parquet", "vocab.json")}
    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "torch": torch.__version__,
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "cuda_available": torch.cuda.is_available(),
        "device": str(device),
        "device_name": torch.cuda.get_device_name(0) if device.type == "cuda" else platform.processor(),
        "seed": SEED,
        "git_commit": (git := git_info())[0],
        "git_dirty": git[1],
        "data_sha256": data_hashes,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--device", default="auto", choices=("auto", "cpu", "cuda"))
    parser.add_argument("--epochs", type=int, default=15)
    parser.add_argument("--batch-size", type=int, default=256)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--embedding", type=int, default=32)
    parser.add_argument("--hidden", type=int, default=64)
    parser.add_argument("--limit", type=int, default=None, help="first N windows per split")
    parser.add_argument("--run-dir", default=None)
    parser.add_argument("--resume", default=None)
    parser.add_argument("--export-embeddings", action="store_true")
    args = parser.parse_args(argv)

    random.seed(SEED)
    np.random.seed(SEED)
    torch.manual_seed(SEED)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(SEED)
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False

    vocab_size = len(json.loads((PROCESSED / "vocab.json")
                                .read_text(encoding="utf-8")))
    (train_in, train_target, _train_raw), (val_in, val_target, _val_raw) = \
        load_data(args.limit, vocab_size)

    if args.resume:
        run_dir = Path(args.resume).resolve()
        config = json.loads((run_dir / "config.json").read_text(encoding="utf-8"))
        state = load_checkpoint(run_dir / "last.pt")
        start_epoch = state["epoch"]
        best = state["best"]
        history = pd.read_csv(run_dir / "history.csv")
        if config.get("vocab_size") != vocab_size:
            raise SystemExit("resume config mismatch: vocab size differs from the run")
        for key, default in (("batch_size", 256), ("lr", 1e-3), ("embedding", 32),
                             ("hidden", 64), ("limit", None)):
            value = getattr(args, key)
            if value != default and value != config.get(key):
                raise SystemExit(f"resume config mismatch for {key}: {value} vs {config.get(key)}")
        restore_rng(state.get("rng"))
        if args.device != "auto":
            config["device"] = args.device
        print(f"resuming {run_dir.name} at epoch {start_epoch}")
    else:
        stamp = time.strftime("%Y%m%d_%H%M%S")
        run_dir = Path(args.run_dir) if args.run_dir else RUNS / f"e4_{stamp}"
        run_dir.mkdir(parents=True, exist_ok=True)
        config = {
            "epochs": args.epochs, "batch_size": args.batch_size, "lr": args.lr,
            "embedding": args.embedding, "hidden": args.hidden,
            "limit": args.limit, "seed": SEED, "device": args.device,
            "vocab_size": vocab_size,
        }
        start_epoch, best = 0, -1.0
        history = pd.DataFrame(columns=["epoch", "train_loss", "val_all",
                                        "val_unk_free", "val_change", "seconds"])
        state = None
        (run_dir / "config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
        (run_dir / "env.json").write_text(json.dumps(env_snapshot(pick_device(args.device)),
                                                     indent=2), encoding="utf-8")

    device = pick_device(config.get("device", args.device))
    model = NextEventGRU(vocab_size, config["embedding"], config["hidden"]).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=config["lr"])
    criterion = nn.CrossEntropyLoss()
    if state is not None:
        model.load_state_dict(state["model"])
        optimizer.load_state_dict(state["optimizer"])
    model.train()

    total = len(train_in)
    for epoch in range(start_epoch, config["epochs"]):
        model.train()
        started = time.time()
        permutation = torch.randperm(total)
        running = 0.0
        for start in range(0, total, config["batch_size"]):
            index = permutation[start:start + config["batch_size"]]
            batch = train_in[index].to(device)
            target = train_target[index].to(device)
            optimizer.zero_grad(set_to_none=True)
            logits = model(batch)
            loss = criterion(logits.reshape(-1, vocab_size), target.reshape(-1))
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0)
            optimizer.step()
            running += loss.item() * len(index)

        metrics = evaluate(model, val_in, val_target, device, vocab_size)
        row = {"epoch": epoch + 1, "train_loss": round(running / total, 4),
               **{f"val_{k}": v for k, v in metrics.items()},
               "seconds": round(time.time() - started, 1)}
        history = pd.concat([history, pd.DataFrame([row])], ignore_index=True)
        history.to_csv(run_dir / "history.csv", index=False)

        payload = {"model": model.state_dict(), "optimizer": optimizer.state_dict(),
                   "epoch": epoch + 1, "best": best, "config": config,
                   "rng": rng_state()}
        save_checkpoint(run_dir / "last.pt", payload)
        if metrics["all"] > best:
            best = metrics["all"]
            save_checkpoint(run_dir / "best.pt", {**payload, "best": best})
        print(f"epoch {epoch + 1:>3} loss {row['train_loss']:.4f} "
              f"val all {metrics['all']:.4f} unk-free {metrics['unk_free']:.4f} "
              f"change {metrics['change']:.4f} ({row['seconds']}s)")

    best_rows = history[history["val_all"] == history["val_all"].max()].iloc[0]
    result = {
        "stage": "E4",
        "run_dir": str(run_dir.relative_to(ROOT)) if run_dir.is_relative_to(ROOT) else str(run_dir),
        "best_epoch": int(best_rows["epoch"]),
        "selected_on": "validation all-position top-1",
        "validation": {k: float(best_rows[f"val_{k}"]) for k in ("all", "unk_free", "change")},
        "config": config,
        "env": env_snapshot(device),
        "test_used": False,
    }
    baselines_path = TABLES / "e4_baselines.csv"
    if baselines_path.exists():
        baselines = pd.read_csv(baselines_path)
        bigram = baselines[(baselines.model == "bigram") & (baselines.split == "validation")]
        result["bigram_validation"] = {row.subset: float(row.accuracy) for row in bigram.itertuples()}
        result["delta_vs_bigram_all"] = round(
            result["validation"]["all"] - result["bigram_validation"]["all"], 4)

    if args.export_embeddings:
        TABLES.mkdir(parents=True, exist_ok=True)
        for name, inputs in (("train", train_in), ("validation", val_in)):
            with torch.no_grad():
                hidden, _ = model.gru(model.embedding(inputs.to(device)))
                pooled = hidden.mean(dim=1).cpu().numpy().astype(np.float32)
            np.save(run_dir / f"embeddings_{name}.npy", pooled)
            result[f"embeddings_{name}"] = list(pooled.shape)

    (run_dir / "metrics.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("best_epoch", "validation", "delta_vs_bigram_all")},
                     indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
