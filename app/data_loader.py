"""Single-source-of-truth loaders reading directly from reports/ and data/."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

REPORTS_DIR = ROOT / "reports"
TABLES_DIR = REPORTS_DIR / "tables"
FIGURES_DIR = REPORTS_DIR / "figures"
PROCESSED_DIR = ROOT / "data" / "processed"
DOCS_DIR = ROOT / "docs"


@st.cache_data(show_spinner=False)
def load_results() -> dict[str, Any]:
    path = REPORTS_DIR / "results.json"
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


@st.cache_data(show_spinner=False)
def load_json_table(filename: str) -> dict[str, Any]:
    path = TABLES_DIR / filename
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


@st.cache_data(show_spinner=False)
def load_csv_table(filename: str) -> pd.DataFrame:
    path = TABLES_DIR / filename
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


@st.cache_data(show_spinner=False)
def load_vocab() -> tuple[dict[str, int], str]:
    """Load train vocabulary with graceful fallback if data/processed is absent."""
    full_vocab = PROCESSED_DIR / "vocab.json"
    if full_vocab.exists():
        with full_vocab.open("r", encoding="utf-8") as fh:
            return json.load(fh), "data/processed/vocab.json (full train vocab)"

    sample_vocab = PROCESSED_DIR / "vocab_sample.json"
    if sample_vocab.exists():
        with sample_vocab.open("r", encoding="utf-8") as fh:
            return json.load(fh), "data/processed/vocab_sample.json (sample vocab)"

    # Fallback: reconstruct approximate top-920 templates from committed E1 table
    templates_csv = TABLES_DIR / "e1_templates.csv"
    if templates_csv.exists():
        df = pd.read_csv(templates_csv).head(920)
        col = "template" if "template" in df.columns else df.columns[0]
        vocab = {"<UNK>": 0}
        for tmpl in df[col].dropna().astype(str):
            if tmpl not in vocab:
                vocab[tmpl] = len(vocab)
        return vocab, "reports/tables/e1_templates.csv (fallback top-920)"

    return {"<UNK>": 0}, "minimal fallback (<UNK> only)"


def list_figures() -> list[Path]:
    if not FIGURES_DIR.exists():
        return []
    return sorted(
        p for p in FIGURES_DIR.glob("*.png") if not p.name.endswith("_sample.png")
    )
