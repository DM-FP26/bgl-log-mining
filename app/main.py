"""Streamlit entry point for the BGL Log Clustering presentation app.

Run from repository root:
    uv run streamlit run app/main.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from app.data_loader import load_results  # noqa: E402
from app.ui import NAV_ITEMS, inject_notion_styles, render_page_header  # noqa: E402
from app.views.clusters import render_clusters  # noqa: E402
from app.views.defense import render_defense  # noqa: E402
from app.views.sandbox import render_sandbox  # noqa: E402
from app.views.verdict import render_verdict  # noqa: E402

st.set_page_config(
    page_title="Clustering Supercomputer Logs",
    layout="wide",
    initial_sidebar_state="collapsed",
)

VALID_SLUGS = {slug for slug, _ in NAV_ITEMS}


def main() -> None:
    inject_notion_styles()
    results = load_results()

    active_slug = st.query_params.get("tab", "overview")
    if isinstance(active_slug, list):
        active_slug = active_slug[0] if active_slug else "overview"
    if active_slug not in VALID_SLUGS:
        active_slug = "overview"

    render_page_header(results, active_slug)

    if active_slug == "overview":
        render_verdict(results, active_slug)
    elif active_slug == "clusters":
        render_clusters(results, active_slug)
    elif active_slug == "parser":
        render_sandbox(active_slug)
    else:
        render_defense(results, active_slug)


if __name__ == "__main__":
    main()
