"""Tab 2: Interactive Explorer for the Two Named Cluster Maps (Annex E)."""

from __future__ import annotations

from typing import Any

import pandas as pd
import plotly.express as px
import streamlit as st

from app.data_loader import load_csv_table


def render_clusters(results: dict[str, Any]) -> None:
    annex_e = results["exploratory_annex"]["E_cluster_naming"]
    official_df = load_csv_table("e_annex_official_cluster_names.csv")
    scen_d_df = load_csv_table("e_annex_scenarioD_cluster_names.csv")

    st.subheader("Two Named Cluster Maps (Annex E — Post-Hoc Interpretation Layer)")
    st.warning(
        "**Methodological Guardrails (`docs/en/cluster-names.md`):** "
        "1) Cluster names are a **post-hoc interpretation layer** (mechanical draft $\rightarrow$ LLM-assisted, "
        "human-audited before commit)—**never ground-truth labels** and never used for training or evaluation. "
        "2) **Never row-pair Cluster IDs across maps:** K-means IDs are arbitrary per run (Official Cluster $N$ "
        "and Scenario D Cluster $N$ are completely unrelated)."
    )

    # Aggregate Contrast KPI Row
    off_agg = annex_e["aggregate_contrast"]["official"]
    d_agg = annex_e["aggregate_contrast"]["scenario_d"]

    m1, m2, m3, m4 = st.columns(4)
    m1.metric(
        "Empty Clusters (k=15)",
        f"Official: {off_agg['empty_clusters']}/15",
        delta=f"Scenario D: {d_agg['empty_clusters']}/15",
        delta_color="normal",
    )
    m2.metric(
        "Largest Cluster Share",
        f"Official: {off_agg['largest_cluster_window_share']:.1%}",
        delta=f"Scenario D: {d_agg['largest_cluster_window_share']:.1%}",
        delta_color="off",
    )
    m3.metric(
        "Max Cluster <UNK> Share",
        f"Official: {off_agg['max_unk_share']:.1%}",
        delta=f"Scenario D: {d_agg['max_unk_share']:.1%}",
        delta_color="off",
    )
    m4.metric(
        "Clusters >60% Alert Windows",
        f"Official: {off_agg['clusters_above_60pct_alert']}",
        delta=f"Scenario D: {d_agg['clusters_above_60pct_alert']} (92.3% & 95.8%)",
        delta_color="normal",
    )

    st.divider()

    col_left, col_right = st.columns(2)

    # LEFT: Official Chronological Test Map
    with col_left:
        st.markdown("#### Map A: Official Chronological Test ($k=15$)")
        hide_ghosts = st.checkbox(
            "Hide 6 empty 'Ghost Neighborhood' clusters on Official Test",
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
                color_continuous_scale="Reds",
                range_color=[0, 100],
                labels={
                    "windows": "Test Windows (n=23,487)",
                    "label": "",
                    "unk_pct": "UNK %",
                },
                hover_data={"alert_pct": True, "unk_pct": True, "windows": True},
                title="Official Test: Dominated by 'The Drift Blob' (97.7% UNK)",
            )
            fig_off.update_layout(height=440, margin=dict(l=10, r=10, t=45, b=10))
            st.plotly_chart(fig_off, use_container_width=True)

            # Single Cluster Drill-down
            selected_off = st.selectbox(
                "Inspect Official Cluster Profile:",
                options=official_df["cluster"].tolist(),
                index=8,
                format_func=lambda cid: (
                    f"Cluster {cid} — {official_df.loc[official_df['cluster'] == cid, 'human_name'].values[0]} "
                    f"({int(official_df.loc[official_df['cluster'] == cid, 'windows'].values[0]):,} windows)"
                ),
            )
            row = official_df[official_df["cluster"] == selected_off].iloc[0]
            if row["windows"] == 0:
                st.info(f"**Cluster {selected_off} ({row['human_name']}):** Empty on chronological test (`0` windows).")
            else:
                st.markdown(
                    f"**Cluster {selected_off} — {row['human_name']}**  \n"
                    f"- **Windows:** `{int(row['windows']):,}` (`{row['windows'] / 23487:.1%}` of test) | "
                    f"**Alert Rate:** `{row['alert_rate']:.1%}` | **UNK Share:** `{row['unk_share']:.1%}`  \n"
                    f"- **Dominant Tags:** `{row['dominant_tags'] if pd.notna(row['dominant_tags']) else 'None (0% alerts)'}`  \n"
                    f"- **Audit Rationale:** {row['rationale']}"
                )
                if pd.notna(row["top_templates"]):
                    templates = [t.strip() for t in str(row["top_templates"]).split("|")]
                    st.code("\n".join(f"• {t}" for t in templates), language="text")

    # RIGHT: Scenario D Random Split Map
    with col_right:
        st.markdown("#### Map B: Scenario D Random Split ($k=15$ Matched)")
        st.caption("Exploratory diagnostic on shuffled pre-test windows (official test untouched).")
        if not scen_d_df.empty:
            view_d = scen_d_df.copy()
            view_d["label"] = view_d.apply(
                lambda r: f"D{int(r['cluster'])}: {r['human_name']}", axis=1
            )
            view_d["alert_pct"] = (view_d["alert_window_rate"].fillna(0) * 100).round(1)
            view_d["unk_pct"] = (view_d["unk_event_share"].fillna(0) * 100).round(2)

            fig_d = px.bar(
                view_d.sort_values("windows", ascending=True),
                x="windows",
                y="label",
                orientation="h",
                color="alert_pct",
                color_continuous_scale="Blues",
                range_color=[0, 100],
                labels={
                    "windows": "D_test Windows (n=20,217)",
                    "label": "",
                    "alert_pct": "Alert %",
                },
                hover_data={"alert_pct": True, "unk_pct": True, "dominant_tag": True},
                title="Scenario D: 0 Empty Clusters & Isolates 92–96% Alert Storms",
            )
            fig_d.update_layout(height=440, margin=dict(l=10, r=10, t=45, b=10))
            st.plotly_chart(fig_d, use_container_width=True)

            selected_d = st.selectbox(
                "Inspect Scenario D Cluster Profile:",
                options=scen_d_df["cluster"].tolist(),
                index=7,
                format_func=lambda cid: (
                    f"Cluster D{cid} — {scen_d_df.loc[scen_d_df['cluster'] == cid, 'human_name'].values[0]} "
                    f"({int(scen_d_df.loc[scen_d_df['cluster'] == cid, 'windows'].values[0]):,} windows)"
                ),
            )
            drow = scen_d_df[scen_d_df["cluster"] == selected_d].iloc[0]
            tag_str = (
                f"{drow['dominant_tag']} ({drow['dominant_tag_share']:.0%})"
                if pd.notna(drow["dominant_tag"])
                else "None (silent background)"
            )
            st.markdown(
                f"**Cluster D{selected_d} — {drow['human_name']}**  \n"
                f"- **Windows:** `{int(drow['windows']):,}` (`{drow['windows'] / 20217:.1%}` of D_test) | "
                f"**Alert Window Rate:** `{drow['alert_window_rate']:.1%}` | **UNK Share:** `{drow['unk_event_share']:.2%}`  \n"
                f"- **Dominant Tag:** `{tag_str}`  \n"
                f"- **Audit Rationale:** {drow['rationale']}"
            )
