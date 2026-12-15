"""Tab 3: Interactive Log Parser."""

from __future__ import annotations

import html

import streamlit as st

from app.code_refs import code_link
from app.data_loader import load_vocab
from app.ui import render_callout, render_stat_strip
from bgllog.masking import template_of
from bgllog.parsing import parse_line
from bgllog.vocab import UNK_ID, encode

PRESET_LOGS: dict[str, str] = {
    "1. Normal kernel register dump": (
        "- 1117838570 2005.06.03 R02-M1-N0-C:J12-U11 2005-06-03-15.42.50.363779 "
        "R02-M1-N0-C:J12-U11 RAS KERNEL INFO iar 00106200 dear 0245a19c"
    ),
    "2. Data TLB fatal alert": (
        "KERNDTLB 1118545530 2005.06.11 R30-M0-N9-C:J16-U01 2005-06-11-20.05.30.123456 "
        "R30-M0-N9-C:J16-U01 RAS KERNEL FATAL data TLB error interrupt"
    ),
    "3. Shifted header (missing repeated node)": (
        "- 1118001200 2005.06.05 R14-M0-N2-C:J03-U01 2005-06-05-09.13.20.000111 "
        "RAS KERNEL INFO instruction cache parity error corrected"
    ),
    "4. Empty log message": (
        "- 1118102400 2005.06.06 R05-M1-N4-C:J08-U01 2005-06-06-13.20.00.500000 "
        "R05-M1-N4-C:J08-U01 RAS KERNEL INFO"
    ),
    "5. New template from later months (Unseen)": (
        "APPSEV 1134500120 2005.12.13 R62-M1-N8-C:J09-U01 2005-12-13-18.55.20.991234 "
        "R62-M1-N8-C:J09-U01 RAS APP FATAL ciod: generated 64 core files for program "
        "/bgl/apps/nek5000/run_9918 from 10.128.44.219"
    ),
    "6. Broken line (filtered out)": (
        "0x00000000 0x00000000 0x00000000 0x00000000"
    ),
}


def render_sandbox(active_tab: str) -> None:
    vocab, _ = load_vocab()

    preset_choice = st.selectbox(
        "Pick an example log line:",
        options=list(PRESET_LOGS.keys()),
    )
    raw_line = st.text_area(
        "Raw log line:",
        value=PRESET_LOGS[preset_choice],
        height=78,
    )

    parsed = parse_line(raw_line)
    if parsed is None:
        render_callout(
            "Filtered out",
            f"Missing a valid subsystem header—dropped by {code_link('parse_line()', 'parsing', active_tab)} (10 lines out of 4.75M).",
        )
        return

    masked_template = template_of(parsed.message)
    token_id = encode(masked_template, vocab)
    is_unk = token_id == UNK_ID

    render_stat_strip(
        [
            {
                "label": "Status",
                "value": "Alert" if parsed.is_alert else "Normal",
                "note": f"Tag: {parsed.label}",
            },
            {
                "label": "Subsystem",
                "value": f"{parsed.type}/{parsed.component}",
                "note": f"Level: {parsed.level}",
            },
            {
                "label": "Node",
                "value": parsed.node,
                "note": "Standard" if parsed.has_repeat else f"{code_link('Shifted header', 'parsing', active_tab)}",
                "raw_note": True,
            },
            {
                "label": "Vocabulary",
                "value": "Unseen" if is_unk else f"#{token_id}",
                "note": f"{code_link('Not in training', 'vocab', active_tab)}" if is_unk else f"{code_link(f'Of {len(vocab):,} templates', 'vocab', active_tab)}",
                "raw_note": True,
            },
        ]
    )

    st.divider()

    col_a, col_b = st.columns(2, gap="large")
    with col_a:
        st.markdown(
            f'<div class="sec-heading">Raw Message ({code_link("parse_line", "parsing", active_tab)})</div>',
            unsafe_allow_html=True,
        )
        raw_disp = html.escape(parsed.message) if parsed.message else "(empty)"
        st.markdown(f'<div class="code-block-mono" style="background:#F7F7F5;">{raw_disp}</div>', unsafe_allow_html=True)
    with col_b:
        st.markdown(
            f'<div class="sec-heading">Cleaned Template ({code_link("template_of", "masking", active_tab)})</div>',
            unsafe_allow_html=True,
        )
        st.markdown(f'<div class="code-block-mono" style="background:#F7F7F5;">{html.escape(masked_template)}</div>', unsafe_allow_html=True)

    st.markdown("<div style='height:0.75rem'></div>", unsafe_allow_html=True)

    if is_unk:
        render_callout(
            f"Mapped to {code_link('Unseen (<UNK>)', 'vocab', active_tab)}",
            "Appeared fewer than 5 times in training. <strong>68.45%</strong> of future test events look like this.",
        )
    else:
        render_callout(
            f"Matched {code_link(f'Template #{token_id}', 'vocab', active_tab)}",
            "Seen at least 5 times in training and recognized by the model.",
        )
