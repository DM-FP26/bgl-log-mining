"""Tab 4: Validation Checks, Models, Charts, and Rules."""

from __future__ import annotations

from typing import Any

import plotly.express as px
import streamlit as st

from app.code_refs import code_link
from app.data_loader import list_figures, load_csv_table
from app.ui import render_callout, render_clean_table, style_monochrome_chart


def render_defense(results: dict[str, Any], active_tab: str) -> None:
    sub1, sub2, sub3, sub4, sub5 = st.tabs(
        [
            "Drift Proof",
            "Robustness",
            "Models",
            "Charts",
            "Rules",
        ]
    )

    with sub1:
        annex_d = results["exploratory_annex"]["D_random_split"]
        render_callout(
            f"{code_link('Shared vocabulary', 'random_split', active_tab)} boosts alignment 10×.",
            f"Shuffling pre-test windows cuts {code_link('unseen events', 'vocab', active_tab)} from <strong>68.45% to 0.21%</strong> and lifts 41-type {code_link('NMI', 'nmi', active_tab)} from <strong>0.0731 to 0.7322</strong>.",
        )

        render_clean_table(
            headers=["Metric", "Future Split", "Shared Vocab (k = 15)", "Shared Vocab (k = 20)"],
            rows=[
                [
                    code_link("Unseen Events", "vocab", active_tab),
                    f"{annex_d['official_reference']['unk_share']:.2%}",
                    f"{annex_d['d_test']['gru64']['unk_event_share']:.2%}",
                    f"{annex_d['d_test']['gru64']['unk_event_share']:.2%}",
                ],
                [
                    f"41-Type Alignment ({code_link('NMI', 'nmi', active_tab)})",
                    f"{annex_d['official_reference']['tag_nmi']:.4f}",
                    f"{annex_d['d_fixed_k15']['tag_nmi']:.4f}",
                    f"{annex_d['d_test']['gru64']['tag_nmi']:.4f}",
                ],
                [
                    f"Alert Alignment ({code_link('NMI', 'nmi', active_tab)})",
                    f"{annex_d['official_reference']['binary_nmi']:.4f}",
                    f"{annex_d['d_fixed_k15']['binary_nmi']:.4f}",
                    f"{annex_d['d_test']['gru64']['binary_nmi']:.4f}",
                ],
                ["Empty Clusters", "6 of 15", "0 of 15", "0 of 20"],
            ],
            mono_cols={1, 2, 3},
            raw_cols={0},
        )

        d_models = load_csv_table("e7_annex_d_models.csv")
        if not d_models.empty:
            with st.expander("Full shared-vocabulary model table"):
                cols = [
                    "representation",
                    "k",
                    "d_val_silhouette",
                    "d_test_silhouette",
                    "d_test_binary_nmi",
                    "d_test_tag_nmi",
                    "d_test_empty_clusters",
                ]
                sub = d_models[[c for c in cols if c in d_models.columns]]
                render_clean_table(
                    headers=["Model", "k", "Val Sil", "Test Sil", "Alert NMI", "41-Type NMI", "Empty"],
                    rows=sub.values.tolist(),
                    mono_cols={1, 2, 3, 4, 5, 6},
                )

    with sub2:
        annex = results["exploratory_annex"]
        render_callout(
            f"Results hold across {code_link('masking', 'masking', active_tab)}, {code_link('noisy nodes', 'ablations', active_tab)}, and {code_link('window sizes', 'ablations', active_tab)}.",
            f"{code_link('Regex masking', 'masking', active_tab)} alone cuts unseen validation events from <strong>70.55% to 19.44%</strong>.",
        )

        st.markdown(
            f'<div class="sec-heading">1. {code_link("Regex Masking", "masking", active_tab)}</div>',
            unsafe_allow_html=True,
        )
        render_clean_table(
            headers=["Setting", "Templates", "Unseen", "Bigram (All)", "Bigram (Known)", "Alert NMI"],
            rows=[
                [
                    "Masking On",
                    f"{results['preprocessing']['vocab_size']:,}",
                    f"{annex['C_masks_off']['val_unk_share_masked']:.2%}",
                    f"{annex['C_masks_off']['bigram_all_masked']:.4f}",
                    f"{annex['C_masks_off']['bigram_unk_free_masked']:.4f}",
                    f"{annex['C_masks_off']['binary_nmi_masked']:.4f}",
                ],
                [
                    "Masking Off",
                    f"{annex['C_masks_off']['vocab_size']:,}",
                    f"{annex['C_masks_off']['val_unk_share']:.2%}",
                    f"{annex['C_masks_off']['bigram_all']:.4f}",
                    f"{annex['C_masks_off']['bigram_unk_free']:.4f}",
                    f"{annex['C_masks_off']['binary_nmi']:.4f}",
                ],
            ],
            mono_cols={1, 2, 3, 4, 5},
        )

        st.divider()

        col_b, col_a = st.columns(2, gap="large")
        with col_b:
            st.markdown(
                f'<div class="sec-heading">2. {code_link("Noisiest Node Removed", "ablations", active_tab)}</div>',
                unsafe_allow_html=True,
            )
            b_df = load_csv_table("e7_annex_b_nodes.csv")
            if not b_df.empty:
                sub_b = b_df[["representation", "variant", "validation_silhouette", "binary_nmi", "tag_nmi", "populated_clusters"]]
                render_clean_table(
                    headers=["Model", "Setting", "Sil", "Alert NMI", "Tag NMI", "Active"],
                    rows=sub_b.values.tolist(),
                    mono_cols={2, 3, 4, 5},
                )
        with col_a:
            st.markdown(
                f'<div class="sec-heading">3. {code_link("Window Size (20 / 30 / 60)", "ablations", active_tab)}</div>',
                unsafe_allow_html=True,
            )
            a_df = load_csv_table("e7_annex_a_windows.csv")
            if not a_df.empty:
                sub_a = a_df[["window_size", "val_windows", "bigram_all", "repeat_last_all", "svd_best_k", "svd_val_silhouette"]]
                render_clean_table(
                    headers=["Window", "Count", "Bigram", "Repeat", "Best k", "Sil"],
                    rows=sub_a.values.tolist(),
                    mono_cols={0, 1, 2, 3, 4, 5},
                )

    with sub3:
        render_callout(
            f"{code_link('GRU', 'gru', active_tab)} beats {code_link('bigram', 'bigram', active_tab)} by +10.34% when events change.",
            f"GRU embeddings also beat {code_link('TF-IDF + SVD', 'tfidf', active_tab)} on validation {code_link('Silhouette', 'silhouette', active_tab)} (<strong>0.7562 vs. 0.6413</strong>).",
        )

        hist_df = load_csv_table("e4_gru_history.csv")
        if not hist_df.empty:
            fig_h = px.line(
                hist_df,
                x="epoch",
                y=["val_all", "val_unk_free", "val_change"],
                markers=True,
                color_discrete_sequence=["#111111", "#6B6A66", "#A6A5A0"],
                labels={"value": "Validation Accuracy", "epoch": "Epoch", "variable": "Slice"},
                title="GRU Validation Accuracy (Best: Epoch 7)",
            )
            fig_h.update_traces(line=dict(width=2.2), marker=dict(size=5))
            fig_h.add_vline(x=7, line_dash="dot", line_color="#111111", annotation_text="Epoch 7 (0.8961)")
            fig_h.update_yaxes(showgrid=True, gridcolor="#EFECE6")
            st.plotly_chart(style_monochrome_chart(fig_h, height=320), use_container_width=True)

        base_df = load_csv_table("e4_baselines.csv")
        if not base_df.empty:
            val_base = base_df[base_df["split"] == "validation"][["model", "subset", "accuracy", "positions"]]
            render_clean_table(
                headers=["Model", "Slice", "Accuracy", "Positions"],
                rows=val_base.values.tolist(),
                mono_cols={2, 3},
            )

    with sub4:
        render_callout(
            f"99.72% of alerts occur inside active {code_link('alert bursts', 'bursts', active_tab)}.",
            f"Only <strong>{results['e6']['usable_population_estimate']}</strong> isolated alert starts exist across 215 days, so pattern mining was skipped.",
        )

        figs = list_figures()
        if figs:
            fig_choice = st.selectbox(
                "Select chart:",
                options=figs,
                format_func=lambda p: p.name.replace("_", " ").replace(".png", ""),
            )
            st.image(str(fig_choice), use_container_width=True)

    with sub5:
        st.markdown(
            '<div style="font-size:0.84rem;color:#4B4A46;margin-bottom:0.65rem;">'
            'Locked on training/validation data before touching the test set. Click any underlined rule to open its implementation on GitHub.'
            '</div>',
            unsafe_allow_html=True,
        )
        decisions = [
            ["1. Cleaning", code_link("Drop 10 broken lines; keep empty messages", "parsing", active_tab), "Avoids arbitrary line deletion"],
            ["2. Masking", code_link("Replace IDs, IPs, hex, and numbers", "masking", active_tab), "358K raw lines -> 4,372 templates"],
            ["3. Vocabulary", code_link("Fit templates on training only (min count 5)", "vocab", active_tab), "920 templates + 1 Unseen ID"],
            ["4. Windows", code_link("30 events per window, non-overlapping", "windows", active_tab), "No duplicate boundary events"],
            ["5. Split", code_link("70 / 15 / 15 chronological at >=1h gaps", "split", active_tab), "Simulates real future deployment"],
            ["6. Labels", code_link("Explicit alert tags (binary + 41 types)", "parsing", active_tab), "Only 40.7% of FATAL lines are alerts"],
            ["7. Embeddings", f"Compare {code_link('TF-IDF + SVD', 'tfidf', active_tab)} vs. {code_link('1-layer GRU', 'gru', active_tab)}", "Tests frequency vs. sequence context"],
            ["8. Clusters", code_link("K-Means (k = 2..20) chosen on validation", "kmeans", active_tab), "Prevents test-set cherry-picking"],
        ]
        render_clean_table(
            headers=["Area", "Choice", "Why"],
            rows=decisions,
            raw_cols={1},
        )
