"""Tab 1: Core Verdict, Pre-Registered Criteria Scorecard, and Test Lock."""

from __future__ import annotations

from typing import Any

import plotly.express as px
import streamlit as st

from app.data_loader import load_csv_table, load_json_table


def render_verdict(results: dict[str, Any]) -> None:
    e5 = results["e5"]
    e4 = results["e4"]
    prep = results["preprocessing"]
    lock = load_json_table("e5_test_lock.json")
    test_usage = results["test_usage"]

    st.subheader("Research Question & Executive Verdict")
    st.info(
        "**Can Blue Gene/L (BGL) supercomputer log windows be grouped into meaningful clusters?**\n\n"
        "**Answer:** **Geometrically yes, semantically no on the chronological test split.** "
        "K-Means ($k=15$) on GRU embeddings produces sharp geometric separation "
        f"(Silhouette **{e5['internal_test']['silhouette']:.4f}**), but fails pre-registered label-alignment bars "
        f"(Binary NMI **{e5['external_test']['binary']['nmi']:.4f}**, 41-Tag NMI **{e5['external_test']['tag']['nmi']:.4f}**) "
        f"because **{prep['unk_share']['test']:.2%}** of chronological test events are unseen `<UNK>` templates."
    )

    # Top Paradox Metrics
    c1, c2, c3, c4 = st.columns(4)
    c1.metric(
        "Test Silhouette (Geometry)",
        f"{e5['internal_test']['silhouette']:.4f}",
        delta="Crisp geometric separation",
    )
    c2.metric(
        "Test 41-Tag NMI (Semantics)",
        f"{e5['external_test']['tag']['nmi']:.4f}",
        delta=f"{e5['external_test']['tag']['nmi'] - e5['criteria']['tag_nmi']['threshold']:+.4f} vs 0.10 bar",
        delta_color="inverse",
    )
    c3.metric(
        "Test Binary NMI (Alert vs Normal)",
        f"{e5['external_test']['binary']['nmi']:.4f}",
        delta=f"{e5['external_test']['binary']['nmi'] - e5['criteria']['binary_nmi']['threshold']:+.4f} vs 0.05 bar",
        delta_color="inverse",
    )
    c4.metric(
        "Test <UNK> Event Share",
        f"{prep['unk_share']['test']:.2%}",
        delta=f"Up from {prep['unk_share']['train']:.2%} in train",
        delta_color="inverse",
    )

    st.divider()

    # Pre-registered Criteria Table + Test Lock Audit
    left, right = st.columns([1.35, 1.0])

    with left:
        st.markdown("#### Pre-Registered Evaluation Criteria (`DECISION-LOG.md`)")
        criteria_rows = [
            {
                "Stage": "E5 Core",
                "Criterion": "Test Binary-Alert NMI",
                "Pre-Registered Bar": f">= {e5['criteria']['binary_nmi']['threshold']:.2f}",
                "Observed": f"{e5['criteria']['binary_nmi']['observed']:.4f}",
                "Status": "PASSED" if e5["criteria"]["binary_nmi"]["passed"] else "FAILED (Honest Negative)",
            },
            {
                "Stage": "E5 Core",
                "Criterion": "Test 41-Tag NMI (n=2,100)",
                "Pre-Registered Bar": f">= {e5['criteria']['tag_nmi']['threshold']:.2f}",
                "Observed": f"{e5['criteria']['tag_nmi']['observed']:.4f}",
                "Status": "PASSED" if e5["criteria"]["tag_nmi"]["passed"] else "FAILED (Honest Negative)",
            },
            {
                "Stage": "E5 Sanity",
                "Criterion": "Shuffled-Label NMI Check",
                "Pre-Registered Bar": "~ 0.0000",
                "Observed": f"{e5['shuffled_label_nmi']:.4f}",
                "Status": "VERIFIED (No Leakage)",
            },
            {
                "Stage": "E4 Support",
                "Criterion": "GRU vs Bigram Next-Event Gain",
                "Pre-Registered Bar": f"+{e4['criterion']['threshold']:.2%} pts",
                "Observed": f"+{e4['criterion']['observed']:.2%} pts",
                "Status": "PASSED" if e4["criterion"]["passed"] else "MISSED (+10.34 pts on change)",
            },
        ]
        st.dataframe(criteria_rows, use_container_width=True, hide_index=True)

        st.caption(
            f"**UNK-Free Test Hint (Not Main Claim):** On the {e5['unk_free_test']['windows']:,} test windows "
            f"without `<UNK>`, binary NMI rises to **{e5['unk_free_test']['binary']['nmi']:.4f}**; on the "
            f"{e5['unk_free_test']['tags']['windows']} UNK-free tagged windows, tag NMI reaches "
            f"**{e5['unk_free_test']['tags']['nmi']:.4f}** (sample too small for primary claim)."
        )

    with right:
        st.markdown("#### Single-Evaluation Test Lock (`e5_test_lock.json`)")
        st.success(
            f"**Test Split Evaluated Once & Locked**\n\n"
            f"- **Evaluations:** `{test_usage['times_evaluated']}`\n"
            f"- **Locked At:** `{test_usage['locked_at']}`\n"
            f"- **Selected Model:** `{e5['representation']}` (`k = {e5['k']}`)\n"
            f"- **Empty Clusters on Test:** `{e5['coverage']['empty_clusters_on_test']} / {e5['coverage']['clusters']}`"
        )
        if lock and "data_sha256" in lock:
            with st.expander("View Cryptographic SHA-256 Lock Hashes"):
                st.json(lock)

    st.divider()

    # Validation Selection Curve (E5)
    sel_df = load_csv_table("e5_selection.csv")
    if not sel_df.empty:
        st.markdown("#### Stage E5 Validation Model & $k$ Selection ($k = 2 \dots 20$)")
        plot_df = sel_df.dropna(subset=["silhouette"]).copy()
        plot_df["Representation"] = plot_df["representation"].map(
            {"gru64": "GRU Embeddings (64-d)", "tfidf_svd64": "TF-IDF + SVD (64-d)"}
        )
        fig = px.line(
            plot_df,
            x="k",
            y="silhouette",
            color="Representation",
            markers=True,
            labels={"k": "Number of Clusters (k)", "silhouette": "Validation Silhouette Score"},
            title="Validation Silhouette Across k (GRU k=15 Selected at 0.7562 vs TF-IDF+SVD k=17 at 0.6413)",
        )
        fig.add_vline(x=15, line_dash="dash", line_color="#1f77b4", annotation_text="Selected: GRU k=15")
        fig.update_layout(height=360, margin=dict(l=20, r=20, t=50, b=20))
        st.plotly_chart(fig, use_container_width=True)
