"""Tab 3: Live Log-to-Template Pipeline Sandbox using src/bgllog/."""

from __future__ import annotations

import streamlit as st

from app.data_loader import load_vocab
from bgllog.masking import template_of
from bgllog.parsing import parse_line
from bgllog.vocab import UNK_ID, encode

PRESET_LOGS: dict[str, str] = {
    "1. Normal Register Dump (Known Template)": (
        "- 1117838570 2005.06.03 R02-M1-N0-C:J12-U11 2005-06-03-15.42.50.363779 "
        "R02-M1-N0-C:J12-U11 RAS KERNEL INFO iar 00106200 dear 0245a19c"
    ),
    "2. KERNDTLB Alert Line (Known Alert Template)": (
        "KERNDTLB 1118545530 2005.06.11 R30-M0-N9-C:J16-U01 2005-06-11-20.05.30.123456 "
        "R30-M0-N9-C:J16-U01 RAS KERNEL FATAL data TLB error interrupt"
    ),
    "3. Irregular Line Missing node_repeat (Structural Parser Test)": (
        "- 1118001200 2005.06.05 R14-M0-N2-C:J03-U01 2005-06-05-09.13.20.000111 "
        "RAS KERNEL INFO instruction cache parity error corrected"
    ),
    "4. Empty Message Body (<EMPTY> Policy)": (
        "- 1118102400 2005.06.06 R05-M1-N4-C:J08-U01 2005-06-06-13.20.00.500000 "
        "R05-M1-N4-C:J08-U01 RAS KERNEL INFO"
    ),
    "5. Post-Day-30 Drifted Template (Maps to <UNK> = 0)": (
        "APPSEV 1134500120 2005.12.13 R62-M1-N8-C:J09-U01 2005-12-13-18.55.20.991234 "
        "R62-M1-N8-C:J09-U01 RAS APP FATAL ciod: generated 64 core files for program "
        "/bgl/apps/nek5000/run_9918 from 10.128.44.219"
    ),
    "6. Broken Continuation Line (Dropped by E2 Rule 1)": (
        "0x00000000 0x00000000 0x00000000 0x00000000"
    ),
}


def render_sandbox() -> None:
    vocab, vocab_source = load_vocab()

    st.subheader("Live Log-to-Template Pipeline Sandbox (`src/bgllog/`)")
    st.caption(
        "Executes your locked Stage E3 functions (`bgllog.parsing.parse_line`, "
        "`bgllog.masking.template_of`, `bgllog.vocab.encode`) live on any raw BGL log line. "
        f"Loaded vocabulary: `{vocab_source}` (**{len(vocab):,}** IDs)."
    )

    preset_choice = st.selectbox(
        "Choose a sample BGL log line (or edit freely below):",
        options=list(PRESET_LOGS.keys()),
    )
    raw_line = st.text_area(
        "Raw BGL Log Line:",
        value=PRESET_LOGS[preset_choice],
        height=85,
    )

    parsed = parse_line(raw_line)
    if parsed is None:
        st.error(
            "**Parser Result (`parse_line` → `None`):** No valid `(type, component, level)` triple found. "
            "Per E2 Decision #1, broken continuation lines (10 lines in full BGL.log) are dropped and logged."
        )
        return

    masked_template = template_of(parsed.message)
    token_id = encode(masked_template, vocab)
    is_unk = token_id == UNK_ID

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Label / Tag", parsed.label, delta="ALERT" if parsed.is_alert else "Normal (-)", delta_color="inverse" if parsed.is_alert else "off")
    c2.metric("Triple", f"{parsed.type} / {parsed.component}", delta=parsed.level, delta_color="off")
    c3.metric("Node Repeat Field", "Present" if parsed.has_repeat else "Absent (Shifted)", delta=parsed.node, delta_color="off")
    c4.metric(
        "Train Vocab ID",
        f"ID {token_id}" if not is_unk else "ID 0 (<UNK>)",
        delta="OOD / Drifted Template" if is_unk else "Known Train Template",
        delta_color="inverse" if is_unk else "normal",
    )

    st.markdown("#### Step-by-Step Transformation")
    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("**1. Extracted Raw Message (`parsed.message`)**")
        st.code(parsed.message if parsed.message else "(empty string)", language="text")
    with col_b:
        st.markdown("**2. Masked Deterministic Template (`template_of`)**")
        st.code(masked_template, language="text")

    if is_unk:
        st.warning(
            "**Why this becomes `<UNK>` (ID 0):** This masked template appeared fewer than 5 times "
            "in the chronological training window (June–Sept 2005). In the chronological test split "
            "(Nov 2005–Jan 2006), **68.45%** of all events map to ID 0."
        )
    else:
        st.success(
            f"**Known Template (`ID {token_id}`):** Matched in the frozen 920-template training vocabulary "
            "(minimum 5 occurrences in train, fitted without label leakage)."
        )
