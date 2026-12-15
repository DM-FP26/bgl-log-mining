"""Streamlit entry point for the BGL Log Mining EDA-Driven Showcase.

Run from repository root:
    streamlit run app/main.py
"""

from __future__ import annotations

import streamlit as st

from app.data_loader import load_results
from app.views.clusters import render_clusters
from app.views.defense import render_defense
from app.views.sandbox import render_sandbox
from app.views.verdict import render_verdict

st.set_page_config(
    page_title="BGL Log Mining — EDA-Driven Audit & Demo",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


def main() -> None:
    results = load_results()
    ds = results["dataset"]
    prep = results["preprocessing"]

    with st.sidebar:
        st.title("BGL Log Mining")
        st.caption("EDA-Driven Rebuild · Group 1")
        st.markdown(
            f"- **Single Source:** `reports/results.json` (v{results['schema_version']})\n"
            f"- **Dataset:** `{ds['lines']:,}` lines · `{ds['alerts']:,}` alerts (`{ds['alert_tags']}` tags)\n"
            f"- **Windows:** `{prep['windows']:,}` (`size={prep['window_size']}`, `step={prep['window_step']}`)\n"
            f"- **Train Vocab:** `{prep['vocab_size']}` IDs (`920` templates + `<UNK>`)\n"
            f"- **Random Seed:** `{results['environment']['seed']}`\n"
            f"- **Test Lock:** `{results['test_usage']['locked_at']}` (`{results['test_usage']['times_evaluated']}x`)"
        )
        st.divider()
        st.markdown("**2-Minute Demo Flow**")
        st.markdown(
            "1. **Verdict & Lock:** Show the geometric vs. semantic paradox.\n"
            "2. **Two Cluster Maps:** Contrast *The Drift Blob* (97.7% UNK) with Scenario D's *DTLB* & *Storage* storms.\n"
            "3. **Live Log Sandbox:** Run `parse_line` + `template_of` live.\n"
            "4. **Q&A Defense Vault:** Answer ablations & E6 skip questions."
        )

    st.title("Clustering BGL Supercomputer Logs — Live Audit & Demo")
    st.caption(
        "All metrics, tables, and cluster profiles are loaded dynamically from committed artifacts "
        "(`reports/results.json`, `reports/tables/*.csv`, and `src/bgllog/`)."
    )

    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "1. Verdict & Test Lock",
            "2. Two Cluster Maps (Annex E)",
            "3. Live Log Pipeline Sandbox",
            "4. Lecturer Q&A Defense Vault",
        ]
    )

    with tab1:
        render_verdict(results)
    with tab2:
        render_clusters(results)
    with tab3:
        render_sandbox()
    with tab4:
        render_defense(results)


if __name__ == "__main__":
    main()
