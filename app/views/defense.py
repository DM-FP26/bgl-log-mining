"""Tab 4: Lecturer Q&A Defense Vault (Scenarios A-D, E4 Curves, EDA & E2 Log)."""

from __future__ import annotations

from typing import Any

import pandas as pd
import plotly.express as px
import streamlit as st

from app.data_loader import list_figures, load_csv_table


def render_defense(results: dict[str, Any]) -> None:
    st.subheader("Lecturer Q&A Defense Vault")
    st.caption("Instant evidence tabs for methodological questions, ablations, and negative-result diagnostics.")

    q1, q2, q3, q4, q5 = st.tabs(
        [
            "1. Drift Proof (Annex D)",
            "2. Ablations (Annex A/B/C)",
            "3. GRU vs Baselines (E4)",
            "4. EDA & E6 Skip (E1)",
            "5. Frozen Decisions (E2)",
        ]
    )

    # --- SUB-TAB 1: ANNEX D ---
    with q1:
        annex_d = results["exploratory_annex"]["D_random_split"]
        st.markdown("#### Q: *How do you prove vocabulary drift—not a broken pipeline—caused the low test NMI?*")
        st.info(
            "**Answer:** In **Scenario D**, we shuffled only the pre-test windows (`134,776` official train+validation windows) "
            "into a 70/15/15 random split **without touching the official test set**. With identical masking, model, and $k$-selection, "
            "event `<UNK>` drops from **68.45% to 0.21%**, empty clusters drop from **6/15 to 0/15**, and matched $k=15$ 41-tag NMI "
            "jumps **10×** from **0.0731 to 0.7322** (**0.7521** at $k=20$)."
        )

        comp_rows = [
            {
                "Metric": "Test Event <UNK> Share",
                "Official E5 (Chronological)": f"{annex_d['official_reference']['unk_share']:.2%}",
                "Scenario D (Matched k=15)": f"{annex_d['d_test']['gru64']['unk_event_share']:.2%}",
                "Scenario D (Selected k=20)": f"{annex_d['d_test']['gru64']['unk_event_share']:.2%}",
            },
            {
                "Metric": "GRU 41-Tag NMI",
                "Official E5 (Chronological)": f"{annex_d['official_reference']['tag_nmi']:.4f}",
                "Scenario D (Matched k=15)": f"{annex_d['d_fixed_k15']['tag_nmi']:.4f}",
                "Scenario D (Selected k=20)": f"{annex_d['d_test']['gru64']['tag_nmi']:.4f}",
            },
            {
                "Metric": "GRU Binary-Alert NMI",
                "Official E5 (Chronological)": f"{annex_d['official_reference']['binary_nmi']:.4f}",
                "Scenario D (Matched k=15)": f"{annex_d['d_fixed_k15']['binary_nmi']:.4f}",
                "Scenario D (Selected k=20)": f"{annex_d['d_test']['gru64']['binary_nmi']:.4f}",
            },
            {
                "Metric": "Empty Clusters",
                "Official E5 (Chronological)": "6 / 15",
                "Scenario D (Matched k=15)": "0 / 15",
                "Scenario D (Selected k=20)": "0 / 20",
            },
        ]
        st.dataframe(comp_rows, use_container_width=True, hide_index=True)

        d_models = load_csv_table("e7_annex_d_models.csv")
        if not d_models.empty:
            with st.expander("Full Scenario D Model Comparison Table (`e7_annex_d_models.csv`)"):
                cols = [
                    "model_id",
                    "representation",
                    "k",
                    "d_val_silhouette",
                    "d_test_silhouette",
                    "d_test_binary_nmi",
                    "d_test_tag_nmi",
                    "d_test_tag_ari",
                    "d_test_empty_clusters",
                ]
                st.dataframe(d_models[[c for c in cols if c in d_models.columns]], use_container_width=True, hide_index=True)

    # --- SUB-TAB 2: ANNEX A, B, C ---
    with q2:
        annex = results["exploratory_annex"]
        st.markdown("#### Q: *Did your preprocessing choices (window size, storm node, or regex masking) distort the results?*")

        st.markdown("**1. Annex C (S1) — Masks On vs. Masks Off (Exact Messages)**")
        st.write(annex["C_masks_off"]["verdict"])
        c_rows = [
            {
                "Setting": "Masked Templates (Locked E2)",
                "Vocab Size": results["preprocessing"]["vocab_size"],
                "Validation UNK": f"{annex['C_masks_off']['val_unk_share_masked']:.2%}",
                "Bigram Top-1 (All)": f"{annex['C_masks_off']['bigram_all_masked']:.4f}",
                "Bigram Top-1 (UNK-Free)": f"{annex['C_masks_off']['bigram_unk_free_masked']:.4f}",
                "Val Binary NMI": f"{annex['C_masks_off']['binary_nmi_masked']:.4f}",
            },
            {
                "Setting": "Exact Messages (Masks Off)",
                "Vocab Size": annex["C_masks_off"]["vocab_size"],
                "Validation UNK": f"{annex['C_masks_off']['val_unk_share']:.2%}",
                "Bigram Top-1 (All)": f"{annex['C_masks_off']['bigram_all']:.4f}",
                "Bigram Top-1 (UNK-Free)": f"{annex['C_masks_off']['bigram_unk_free']:.4f}",
                "Val Binary NMI": f"{annex['C_masks_off']['binary_nmi']:.4f}",
            },
        ]
        st.dataframe(c_rows, use_container_width=True, hide_index=True)

        st.markdown("**2. Annex B (S2) — Single Storm Node Ablation (`R30-M0-N9-C:J16-U01`, 43.7% of alerts)**")
        st.write(annex["B_node_stratification"]["verdict"])
        b_df = load_csv_table("e7_annex_b_nodes.csv")
        if not b_df.empty:
            st.dataframe(b_df, use_container_width=True, hide_index=True)

        st.markdown("**3. Annex A (S3) — Window Size Sensitivity (20 vs. 30 vs. 60 Events)**")
        st.write(annex["A_window_size"]["verdict"])
        a_df = load_csv_table("e7_annex_a_windows.csv")
        if not a_df.empty:
            st.dataframe(
                a_df[["window_size", "train_windows", "val_windows", "bigram_all", "repeat_last_all", "svd_best_k", "svd_val_silhouette"]],
                use_container_width=True,
                hide_index=True,
            )

    # --- SUB-TAB 3: E4 GRU VS BASELINES ---
    with q3:
        st.markdown("#### Q: *Why keep GRU embeddings if next-event accuracy only beat bigram by +0.84 points?*")
        st.info(
            "**Answer:** Stage E4 had two distinct roles: (1) an honest next-event check where GRU (`0.8961`) missed "
            "the pre-registered `+2.0` pt bar over bigram (`0.8877`) overall, though it gained **+10.34 points** on event-transition "
            "positions (`0.3678` vs `0.2644`); and (2) providing a sequence-aware representation candidate for E5 clustering, "
            "where GRU embeddings beat TF-IDF+SVD on validation silhouette (`0.7562` vs `0.6413`) and validation tag NMI (`0.4826` vs `0.2306`)."
        )

        hist_df = load_csv_table("e4_gru_history.csv")
        if not hist_df.empty:
            fig_h = px.line(
                hist_df,
                x="epoch",
                y=["val_all", "val_unk_free", "val_change"],
                markers=True,
                labels={"value": "Validation Top-1 Accuracy", "epoch": "Epoch", "variable": "Evaluation Slice"},
                title="GRU Validation Accuracy Across 15 Epochs (Best Checkpoint: Epoch 7)",
            )
            fig_h.add_vline(x=7, line_dash="dash", line_color="green", annotation_text="Best Epoch 7 (0.8961)")
            fig_h.update_layout(height=340, margin=dict(l=20, r=20, t=45, b=20))
            st.plotly_chart(fig_h, use_container_width=True)

        base_df = load_csv_table("e4_baselines.csv")
        if not base_df.empty:
            val_base = base_df[base_df["split"] == "validation"]
            st.dataframe(val_base, use_container_width=True, hide_index=True)

    # --- SUB-TAB 4: EDA & E6 SKIP ---
    with q4:
        eda = results["eda"]
        st.markdown("#### Q: *Why did you skip pattern mining (Stage E6)?*")
        st.warning(
            f"**Pre-Registered Viability Gate Failed in E1:** **{eda['prealert_circular_share']:.2%}** of alert lines "
            f"already have another alert within 60 seconds (mean `{eda['prealert_mean_earlier']:.1f}` earlier alerts), "
            f"leaving only `{results['e6']['usable_population_estimate']}` storm-start alerts across 215 days. "
            "Mining pre-alert windows would have suffered from severe circularity, so E6 was skipped before touching test."
        )

        figs = list_figures()
        if figs:
            fig_choice = st.selectbox(
                "Inspect Stage E1 EDA Figures (`reports/figures/`):",
                options=figs,
                format_func=lambda p: p.name,
            )
            st.image(str(fig_choice), caption=fig_choice.name, use_container_width=True)

    # --- SUB-TAB 5: FROZEN E2 DECISION LOG ---
    with q5:
        st.markdown("#### Frozen E2 Decision Table (`docs/decisions/DECISION-LOG.md`, Locked 2026-12-09)")
        decisions = [
            ("1. Parser & Cleaning", "e1_02_dirty_data.csv", "Structural (type, component, level) detection; drop 10 continuations; keep <EMPTY>"),
            ("2. Regex Masks", "e1_06_top_templates.csv", "Mask MAC, IP, NODE, HEX, NUM; keep case/words (82x compression: 358,352 -> 4,372)"),
            ("3. Template Method", "e1_07_drift.csv", "Deterministic mask + dictionary fitted on train only (no Drain3 state)"),
            ("4. Window Size", "e1_08_window_evidence.csv", "30 events primary (20 and 60 as validation ablations)"),
            ("5. Window Step", "e1_08_window_evidence.csv", "Non-overlapping step = 30 to prevent boundary duplication"),
            ("6. Split & Gap", "e2_split_candidates.csv", "Chronological 70/15/15 snapped to >=1h quiet gaps (110,693 / 24,083 / 23,487 windows)"),
            ("7. Vocabulary Policy", "e2_vocab_coverage.csv", "Train count >= 5 (920 templates) + 1 <UNK> ID = 921 total IDs"),
            ("8. Unseen-Event Policy", "e2_vocab_coverage.csv", "Single <UNK> ID (0); report both all-window and UNK-free views"),
            ("9. Label Definition", "e1_03_level_vs_alert.csv", "Binary alert primary; 41 tags secondary (only 40.7% of FATAL lines are alerts)"),
            ("10. Model Family", "e1_04_burstiness.csv", "Majority, repeat-last, bigram baselines + 1-layer GRU (emb 32, hidden 64)"),
            ("11. Clustering Repr.", "e1_06 / e1_07", "TF-IDF+SVD(64) vs GRU embeddings(64), selected on validation silhouette"),
            ("12. Clustering & k", "Pre-registered rule", "KMeans over k=2..20 fitted on train; choose k by validation silhouette"),
            ("13-14. Metrics", "e1_03 / e1_05", "Silhouette, DB, CH + NMI, ARI, homogeneity, completeness, purity + shuffled sanity"),
            ("15. Pattern Mining (E6)", "e1_09 / e1_10", "Skipped (99.72% circular pre-alerts failed E1 viability gate)"),
        ]
        st.dataframe(
            pd.DataFrame(decisions, columns=["Decision", "EDA Evidence", "Frozen Choice"]),
            use_container_width=True,
            hide_index=True,
        )
