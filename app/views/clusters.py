"""Tab 2: Side-by-Side Cluster Comparison."""

from __future__ import annotations

import html
from typing import Any

import pandas as pd
import plotly.express as px
import streamlit as st

from app.code_refs import code_link
from app.data_loader import load_csv_table
from app.ui import render_callout, render_stat_strip, style_monochrome_chart


def _short_sentence(text: str) -> str:
    clean = " ".join(str(text).split())
    first = clean.split(". ")[0].strip()
    return first if first.endswith(".") else f"{first}."


def render_clusters(results: dict[str, Any], active_tab: str) -> None:
    annex_e = results["exploratory_annex"]["E_cluster_naming"]
    official_df = load_csv_table("e_annex_official_cluster_names.csv")
    scen_d_df = load_csv_table("e_annex_scenarioD_cluster_names.csv")

    render_callout(
        "Why the two splits look completely different",
        f"{code_link('Future logs', 'split', active_tab)} cluster by <strong>{code_link('unseen templates', 'vocab', active_tab)}</strong>. "
        f"{code_link('Shuffled logs', 'random_split', active_tab)} with shared vocabulary cluster by <strong>real system failures</strong>.",
    )

    off_agg = annex_e["aggregate_contrast"]["official"]
    d_agg = annex_e["aggregate_contrast"]["scenario_d"]

    render_stat_strip(
        [
            {
                "label": "Empty Clusters",
                "value": f"{off_agg['empty_clusters']} vs {d_agg['empty_clusters']}",
                "note": "Future vs. shared vocab",
            },
            {
                "label": "Largest Cluster",
                "value": f"{off_agg['largest_cluster_window_share']:.1%} vs {d_agg['largest_cluster_window_share']:.1%}",
                "note": "One blob vs. balanced",
            },
            {
                "label": "Peak Unseen Share",
                "value": f"{off_agg['max_unk_share']:.1%} vs {d_agg['max_unk_share']:.1%}",
                "note": "Top cluster novelty",
            },
            {
                "label": "Pure Alert Clusters",
                "value": f"{off_agg['clusters_above_60pct_alert']} vs {d_agg['clusters_above_60pct_alert']}",
                "note": ">60% alert rate",
            },
        ]
    )

    st.divider()

    col_left, col_right = st.columns(2, gap="large")

    # LEFT: Chronological Test Split
    with col_left:
        st.markdown(
            f'<div class="sec-heading">Future Logs ({code_link("Chronological Split", "split", active_tab)})</div>',
            unsafe_allow_html=True,
        )
        hide_ghosts = st.checkbox(
            "Hide 6 empty clusters",
            value=False,
            key="hide_ghosts",
        )
        if not official_df.empty:
            view_off = official_df.copy()
            if hide_ghosts:
                view_off = view_off[view_off["windows"] > 0].copy()
            view_off["label"] = view_off.apply(
                lambda r: f"C{int(r['cluster'])}: {r['human_name']}", axis=1
            )
            view_off["unk_pct"] = (view_off["unk_share"].fillna(0) * 100).round(1)
            view_off["alert_pct"] = (view_off["alert_rate"].fillna(0) * 100).round(1)

            fig_off = px.bar(
                view_off.sort_values("windows", ascending=True),
                x="windows",
                y="label",
                orientation="h",
                color="unk_pct",
                color_continuous_scale=["#D3D1CB", "#6B6A66", "#111111"],
                range_color=[0, 100],
                labels={
                    "windows": "Windows (n = 23,487)",
                    "label": "",
                    "unk_pct": "Unseen %",
                },
                hover_data={"alert_pct": True, "unk_pct": True, "windows": True},
                title="Grouped by Novelty (Darker = More Unseen)",
            )
            st.plotly_chart(style_monochrome_chart(fig_off, height=420), use_container_width=True)

            selected_off = st.selectbox(
                "Inspect cluster:",
                options=official_df["cluster"].tolist(),
                index=8,
                format_func=lambda cid: (
                    f"C{cid} — {official_df.loc[official_df['cluster'] == cid, 'human_name'].values[0]} "
                    f"({int(official_df.loc[official_df['cluster'] == cid, 'windows'].values[0]):,})"
                ),
            )
            row = official_df[official_df["cluster"] == selected_off].iloc[0]
            if row["windows"] == 0:
                st.markdown(
                    f'<div class="detail-card">'
                    f'<div class="detail-head"><span class="detail-title">C{selected_off} · {html.escape(str(row["human_name"]))}</span>'
                    f'<span class="detail-badge">Empty</span></div>'
                    f'<div class="detail-desc">No future test windows landed here.</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
            else:
                tags = html.escape(str(row["dominant_tags"])) if pd.notna(row["dominant_tags"]) else "None"
                tmpl_html = ""
                if pd.notna(row["top_templates"]):
                    templates = [html.escape(t.strip()) for t in str(row["top_templates"]).split("|")[:2]]
                    tmpl_html = f'<div class="code-block-mono">{"<br>".join(templates)}</div>'
                card_html = (
                    f'<div class="detail-card">'
                    f'<div class="detail-head"><span class="detail-title">C{selected_off} · {html.escape(str(row["human_name"]))}</span>'
                    f'<span class="detail-badge">{int(row["windows"]):,} windows ({row["windows"] / 23487:.1%})</span></div>'
                    f'<div class="detail-pills">'
                    f'<span class="detail-pill">Alerts {row["alert_rate"]:.1%}</span>'
                    f'<span class="detail-pill">Unseen {row["unk_share"]:.1%}</span>'
                    f'<span class="detail-pill">Tags: {tags}</span>'
                    f'</div>'
                    f'<div class="detail-desc">{html.escape(_short_sentence(str(row["rationale"])))} ({code_link("post-hoc summary", "cluster_naming", active_tab)})</div>'
                    f'{tmpl_html}'
                    f'</div>'
                )
                st.markdown(card_html, unsafe_allow_html=True)

    # RIGHT: Random Split (Same Vocabulary)
    with col_right:
        st.markdown(
            f'<div class="sec-heading">{code_link("Shared Vocabulary", "random_split", active_tab)} (Random Split)</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div style="font-size:0.83rem;color:#4B4A46;margin-bottom:0.55rem;">'
            f'{code_link("Shuffled pre-test windows", "random_split", active_tab)} (official test set untouched).'
            f'</div>',
            unsafe_allow_html=True,
        )
        if not scen_d_df.empty:
            view_d = scen_d_df.copy()
            view_d["label"] = view_d.apply(
                lambda r: f"R{int(r['cluster'])}: {r['human_name']}", axis=1
            )
            view_d["alert_pct"] = (view_d["alert_window_rate"].fillna(0) * 100).round(1)
            view_d["unk_pct"] = (view_d["unk_event_share"].fillna(0) * 100).round(2)

            fig_d = px.bar(
                view_d.sort_values("windows", ascending=True),
                x="windows",
                y="label",
                orientation="h",
                color="alert_pct",
                color_continuous_scale=["#D3D1CB", "#6B6A66", "#111111"],
                range_color=[0, 100],
                labels={
                    "windows": "Windows (n = 20,217)",
                    "label": "",
                    "alert_pct": "Alert %",
                },
                hover_data={"alert_pct": True, "unk_pct": True, "dominant_tag": True},
                title="Grouped by Failure Type (Darker = More Alerts)",
            )
            st.plotly_chart(style_monochrome_chart(fig_d, height=420), use_container_width=True)

            selected_d = st.selectbox(
                "Inspect cluster:",
                options=scen_d_df["cluster"].tolist(),
                index=7,
                format_func=lambda cid: (
                    f"R{cid} — {scen_d_df.loc[scen_d_df['cluster'] == cid, 'human_name'].values[0]} "
                    f"({int(scen_d_df.loc[scen_d_df['cluster'] == cid, 'windows'].values[0]):,})"
                ),
            )
            drow = scen_d_df[scen_d_df["cluster"] == selected_d].iloc[0]
            tag_str = (
                f"{html.escape(str(drow['dominant_tag']))} ({drow['dominant_tag_share']:.0%})"
                if pd.notna(drow["dominant_tag"])
                else "Normal"
            )
            d_card_html = (
                f'<div class="detail-card">'
                f'<div class="detail-head"><span class="detail-title">R{selected_d} · {html.escape(str(drow["human_name"]))}</span>'
                f'<span class="detail-badge">{int(drow["windows"]):,} windows ({drow["windows"] / 20217:.1%})</span></div>'
                f'<div class="detail-pills">'
                f'<span class="detail-pill">Alerts {drow["alert_window_rate"]:.1%}</span>'
                f'<span class="detail-pill">Unseen {drow["unk_event_share"]:.2%}</span>'
                f'<span class="detail-pill">Type: {tag_str}</span>'
                f'</div>'
                f'<div class="detail-desc">{html.escape(_short_sentence(str(drow["rationale"])))} ({code_link("post-hoc summary", "cluster_naming", active_tab)})</div>'
                f'</div>'
            )
            st.markdown(d_card_html, unsafe_allow_html=True)
