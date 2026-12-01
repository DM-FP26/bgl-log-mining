"""Inference on raw BGL lines with the committed artifacts (used by the app; no Streamlit imports).

Pipeline: parse fields -> clean message -> Drain3 *match* (never learns) -> vocabulary index ->
fixed windows -> RNN embedding -> K-Means cluster.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import torch

from bgllog.embed import embed_windows
from bgllog.io import REPO_ROOT, load_config
from bgllog.models import LogRNN, build_model
from bgllog.parsing import build_template_miner, clean_content, parse_line
from bgllog.patterns import collapse_repeats, is_subsequence
from bgllog.windows import apply_vocab, window_starts

UNSEEN = -1  # Drain3 found no matching template


@dataclass
class Artifacts:
    cfg: dict
    miner: object
    vocab: dict[int, int]
    templates: dict[int, str]
    model: LogRNN
    bundle: dict
    profiles: dict[int, dict]
    rules: pd.DataFrame
    sequences: pd.DataFrame


def load_artifacts(root: Path = REPO_ROOT, config: dict | None = None) -> Artifacts:
    """Load every committed artifact needed for inference (CPU only)."""
    cfg = config or load_config()
    art = root / "artifacts"
    name = cfg["app"]["model"]
    state = art / "drain3_state.bin"
    if not state.is_file():
        raise FileNotFoundError(f"missing {state}")
    miner = build_template_miner(cfg, persist_path=state)
    miner.persistence_handler = None  # the app must never rewrite the saved templates
    vocab_data = json.loads((art / "vocab.json").read_text(encoding="utf-8"))
    model_cfg = json.loads((art / "models" / name / "config.json").read_text(encoding="utf-8"))["model"]
    model = build_model(model_cfg, int(model_cfg["vocab_size"]), name)
    checkpoint = torch.load(art / "models" / name / "best.pt", map_location="cpu", weights_only=False)
    model.load_state_dict(checkpoint["model"])
    profiles = json.loads((art / "clusters" / "cluster_profiles.json").read_text(encoding="utf-8"))
    templates = pd.read_csv(root / "data" / "processed" / "templates.csv")
    return Artifacts(
        cfg=cfg, miner=miner,
        vocab={int(e): int(i) for e, i in vocab_data["event_to_index"].items()},
        templates={int(r.event_id): str(r.template) for r in templates.itertuples()},
        model=model.eval(), bundle=joblib.load(art / "clusters" / f"kmeans_{name}.joblib"),
        profiles={int(p["cluster"]): p for p in profiles},
        rules=pd.read_csv(art / "patterns" / "rules.csv"),
        sequences=pd.read_csv(art / "patterns" / "seq_patterns.csv"),
    )


def parse_lines(text: str) -> list[dict]:
    """One row per non-blank input line; ``parse_ok`` is False for lines that are not in BGL format."""
    rows = []
    for number, raw in enumerate(text.split("\n"), start=1):
        if not raw.strip():
            continue
        fields = parse_line(raw)
        rows.append({"line_no": number, **fields} if fields else {"line_no": number, "parse_ok": False, "content": raw})
    return rows


def to_event_ids(rows: list[dict], miner) -> np.ndarray:
    """Drain3 template id per row, matching without learning; ``UNSEEN`` when nothing matches."""
    cache: dict[str, int] = {}
    ids = np.full(len(rows), UNSEEN, dtype=np.int64)
    for index, row in enumerate(rows):
        message = clean_content(row["content"])
        if message not in cache:
            match = miner.match(message, full_search_strategy="fallback")
            cache[message] = match.cluster_id if match else UNSEEN
        ids[index] = cache[message]
    return ids


def make_windows(ids: np.ndarray, size: int, step: int) -> np.ndarray:
    """Full windows only, as an ``(N, size)`` array."""
    starts = window_starts(len(ids), size, step)
    return ids[starts[:, None] + np.arange(size)[None, :]]


def embed(windows: np.ndarray, artifacts: Artifacts) -> np.ndarray:
    return embed_windows(artifacts.model, windows, pooling=artifacts.cfg["embed"]["pooling"], batch_size=512)


def assign_cluster(embeddings: np.ndarray, bundle: dict) -> tuple[np.ndarray, np.ndarray]:
    """Cluster id and Euclidean distance to its centroid, for each embedding."""
    scaled = bundle["scaler"].transform(embeddings.astype(np.float32))
    distances = bundle["model"].transform(scaled)
    clusters = bundle["model"].predict(scaled)
    return clusters, distances[np.arange(len(clusters)), clusters]


def match_patterns(event_ids: np.ndarray, artifacts: Artifacts) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Mined rules whose items all occur in the window, and sequential patterns it contains in order."""
    present = {int(e) for e in event_ids}
    sequence = collapse_repeats(event_ids)
    rule_hit = [set(map(int, str(s).split())) <= present for s in artifacts.rules["antecedent_event_ids"]]
    seq_hit = [is_subsequence(tuple(map(int, str(s).split())), sequence) for s in artifacts.sequences["event_ids"]]
    return artifacts.rules[np.asarray(rule_hit, dtype=bool)], artifacts.sequences[np.asarray(seq_hit, dtype=bool)]


def analyze(text: str, artifacts: Artifacts) -> dict:
    """Full pipeline on pasted text. Raises ``ValueError`` (Indonesian message) on unusable input."""
    size, step = artifacts.cfg["windows"]["size"], artifacts.cfg["windows"]["step"]
    rows = parse_lines(text)
    limit = artifacts.cfg["app"]["max_input_lines"]
    if len(rows) > limit:
        raise ValueError(f"Terlalu banyak baris ({len(rows)}). Maksimum {limit} baris.")
    good = [row for row in rows if row["parse_ok"]]
    if rows and not good:
        raise ValueError("Format tidak dikenali. Setiap baris harus berformat log BGL: "
                         "label, timestamp, tanggal, node, waktu, node, tipe, komponen, level, pesan.")
    if len(good) < size:
        raise ValueError(f"Baris terlalu sedikit: {len(good)} baris valid, minimal {size} baris.")
    events = to_event_ids(good, artifacts.miner)
    tokens = apply_vocab(events, artifacts.vocab)
    windows = make_windows(tokens, size, step)
    clusters, distances = assign_cluster(embed(windows, artifacts), artifacts.bundle)
    covered = (len(windows) - 1) * step + size
    return {
        "rows": good, "n_rejected": len(rows) - len(good), "event_ids": events, "tokens": tokens,
        "windows": [
            {"start": i * step, "end": i * step + size, "cluster": int(c), "distance": float(d),
             "unk_share": float((windows[i] == 1).mean())}
            for i, (c, d) in enumerate(zip(clusters, distances))
        ],
        "n_unused_tail": len(good) - covered,
    }
