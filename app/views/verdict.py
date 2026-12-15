"""Tab 1: Punchy Overview & Key Results."""

from __future__ import annotations

from typing import Any

import plotly.express as px
import streamlit as st

from app.code_refs import code_link
from app.data_loader import load_csv_table
from app.ui import (
    render_callout,
    render_clean_table,
    render_stat_strip,
    style_monochrome_chart,
)


def render_verdict(results: dict[str, Any], active_tab: str) -> None:
    e5 = results["e5"]
    e4 = results["e4"]
    prep = results["preprocessing"]

    sil = e5["internal_test"]["silhouette"]
    tag_nmi = e5["external_test"]["tag"]["nmi"]
    bin_nmi = e5["external_test"]["binary"]["nmi"]
    test_unk = prep["unk_share"]["test"]
    k_val = e5["k"]
    win_sz = prep["window_size"]

    render_callout(
        f"Clusters form cleanly, but {code_link('template drift', 'vocab', active_tab)} breaks future label matching.",
        f"On future logs, <strong>{test_unk:.2%}</strong> of events are {code_link('unseen templates', 'vocab', active_tab)}—so windows group by novelty instead of alert type.",
    )

    render_stat_strip(
        [
            {
                "label": "Cluster Separation",
                "value": f"{sil:.4f}",
                "note": f"{code_link('Silhouette', 'silhouette', active_tab)} · Tight geometry",
                "raw_note": True,
            },
            {
                "label": "Unseen Future Events",
                "value": f"{test_unk:.2%}",
                "note": f"Up from {prep['unk_share']['train']:.2%} in {code_link('training', 'vocab', active_tab)}",
                "raw_note": True,
            },
            {
                "label": "41-Type Alignment",
                "value": f"{tag_nmi:.4f}",
                "note": f"{code_link('NMI', 'nmi', active_tab)} · Target >= {e5['criteria']['tag_nmi']['threshold']:.2f}",
                "raw_note": True,
            },
            {
                "label": "Alert Alignment",
                "value": f"{bin_nmi:.4f}",
                "note": f"{code_link('NMI', 'nmi', active_tab)} · Target >= {e5['criteria']['binary_nmi']['threshold']:.2f}",
                "raw_note": True,
            },
        ]
    )

    st.divider()

    left, right = st.columns([1.45, 1.0], gap="large")

    with left:
        st.markdown('<div class="sec-heading">Results vs. Targets</div>', unsafe_allow_html=True)
        render_clean_table(
            headers=["Check", "Target", "Result", "Takeaway"],
            rows=[
                [f"Alert vs. Normal ({code_link('NMI', 'nmi', active_tab)})", f">= {e5['criteria']['binary_nmi']['threshold']:.2f}", f"{bin_nmi:.4f}", "Below target"],
                [f"41 Alert Types ({code_link('NMI', 'nmi', active_tab)})", f">= {e5['criteria']['tag_nmi']['threshold']:.2f}", f"{tag_nmi:.4f}", "Below target"],
                [code_link("Shuffled Labels Check", "sanity", active_tab), "~ 0.00", f"{e5['shuffled_label_nmi']:.4f}", "No data leakage"],
                [f"Next-Event Gain vs. {code_link('Bigram', 'bigram', active_tab)}", f"+{e4['criterion']['threshold']:.2%}", f"+{e4['criterion']['observed']:.2%}", "+10.34% on changes"],
            ],
            mono_cols={1, 2},
            raw_cols={0},
        )

        st.markdown(
            f'<div style="font-size:0.83rem;color:#4B4A46;margin-top:0.35rem;">'
            f'Without {code_link("unseen events", "vocab", active_tab)}, alert alignment jumps to <strong>{e5["unk_free_test"]["binary"]["nmi"]:.4f}</strong> '
            f'and 41-type alignment reaches <strong>{e5["unk_free_test"]["tags"]["nmi"]:.4f}</strong>.'
            f'</div>',
            unsafe_allow_html=True,
        )

    with right:
        st.markdown('<div class="sec-heading">Setup</div>', unsafe_allow_html=True)
        gru_link = code_link("GRU", "gru", active_tab)
        km_link = code_link(f"K-Means (k = {k_val})", "kmeans", active_tab)
        win_link = code_link(f"{win_sz} events", "windows", active_tab)
        split_link = code_link("Evaluated once", "split", active_tab)
        setup_html = (
            '<div class="kv-table">'
            f'<div class="kv-row"><span class="kv-k">Model</span><span class="kv-v">{gru_link} + {km_link}</span></div>'
            f'<div class="kv-row"><span class="kv-k">Window Size</span><span class="kv-v">{win_link}</span></div>'
            f'<div class="kv-row"><span class="kv-k">Test Split</span><span class="kv-v">{split_link}</span></div>'
            f'<div class="kv-row"><span class="kv-k">Empty Clusters</span><span class="kv-v">{e5["coverage"]["empty_clusters_on_test"]} of {e5["coverage"]["clusters"]}</span></div>'
            f'<div class="kv-row"><span class="kv-k">Largest Cluster</span><span class="kv-v">{e5["coverage"]["dominant_cluster"]["window_share"]:.1%} of windows</span></div>'
            '</div>'
        )
        st.markdown(setup_html, unsafe_allow_html=True)

    st.divider()

    sel_df = load_csv_table("e5_selection.csv")
    if not sel_df.empty:
        st.markdown(
            f'<div class="sec-heading">Choosing the Cluster Count ({code_link("GRU", "gru", active_tab)} vs. {code_link("TF-IDF + SVD", "tfidf", active_tab)})</div>',
            unsafe_allow_html=True,
        )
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
            color_discrete_map={
                "GRU Embeddings (64-d)": "#111111",
                "TF-IDF + SVD (64-d)": "#8E8D88",
            },
            labels={"k": "Clusters (k)", "silhouette": "Silhouette"},
            title="Validation Silhouette Across k (k = 15 Selected)",
        )
        fig.update_traces(line=dict(width=2.2), marker=dict(size=6))
        fig.add_vline(
            x=15,
            line_dash="dot",
            line_color="#111111",
            annotation_text="Selected: k = 15",
            annotation_position="top left",
        )
        fig.update_yaxes(showgrid=True, gridcolor="#EFECE6")
        st.plotly_chart(style_monochrome_chart(fig, height=320), use_container_width=True)
