"""Sharp, high-contrast light-mode UI components for Streamlit."""

from __future__ import annotations

import html
from typing import Any

import plotly.graph_objects as go
import streamlit as st

NAV_ITEMS: list[tuple[str, str]] = [
    ("overview", "Overview"),
    ("clusters", "Clusters"),
    ("parser", "Live Parser"),
    ("checks", "Checks"),
]


def inject_notion_styles() -> None:
    css = """
<style>
:root {
    --bg-page: #FFFFFF;
    --bg-subtle: #F7F7F5;
    --border-hairline: #E6E5E1;
    --ink-primary: #111111;
    --ink-body: #222220;
    --ink-muted: #454440;
}

/* Native system font stack for maximum Retina sharpness */
html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"],
section[data-testid="stSidebar"], [data-testid="stBottom"] {
    background-color: #FFFFFF !important;
    color: #222220 !important;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif !important;
    -webkit-font-smoothing: antialiased;
}

code, pre, .mono {
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", monospace !important;
}

code {
    background-color: #F2F1ED !important;
    color: #111111 !important;
    padding: 0.12em 0.36em !important;
    border-radius: 4px !important;
    font-size: 0.85em !important;
    border: none !important;
}

/* Override Streamlit's client-side Dark Mode Emotion CSS on all widgets */
html body .stApp [data-testid="stMarkdownContainer"] p,
html body .stApp [data-testid="stMarkdownContainer"] li,
html body .stApp [data-testid="stMarkdownContainer"] span,
html body .stApp [data-testid="stWidgetLabel"] label,
html body .stApp [data-testid="stWidgetLabel"] p,
html body .stApp [data-testid="stWidgetLabel"] span,
html body .stApp [data-testid="stCheckbox"] label,
html body .stApp [data-testid="stCheckbox"] p,
html body .stApp [data-testid="stCheckbox"] span,
html body .stApp [data-testid="stCaptionContainer"] p,
html body .stApp [data-testid="stExpander"] summary,
html body .stApp [data-testid="stExpander"] summary p,
html body .stApp [data-testid="stExpander"] summary span {
    color: #222220 !important;
    opacity: 1 !important;
}

/* Sub-tabs (inside Checks) — force crisp dark labels even when OS/browser is in Dark Mode */
html body .stApp .stTabs [data-baseweb="tab-list"] {
    gap: 1.75rem !important;
    background: transparent !important;
    border-bottom: 1px solid #E6E5E1 !important;
    padding: 0 !important;
    margin-bottom: 1.45rem !important;
}

html body .stApp .stTabs button[data-baseweb="tab"],
html body .stApp .stTabs button[data-baseweb="tab"] p,
html body .stApp .stTabs button[data-baseweb="tab"] span,
html body .stApp .stTabs button[data-baseweb="tab"] div {
    height: 38px !important;
    padding: 0 2px !important;
    color: #454440 !important;
    font-weight: 500 !important;
    font-size: 0.91rem !important;
    background: transparent !important;
    border: none !important;
    border-bottom: 2px solid transparent !important;
    border-radius: 0 !important;
    opacity: 1 !important;
}

html body .stApp .stTabs button[data-baseweb="tab"]:hover,
html body .stApp .stTabs button[data-baseweb="tab"]:hover p,
html body .stApp .stTabs button[data-baseweb="tab"]:hover span {
    color: #111111 !important;
}

html body .stApp .stTabs button[data-baseweb="tab"][aria-selected="true"],
html body .stApp .stTabs button[data-baseweb="tab"][aria-selected="true"] p,
html body .stApp .stTabs button[data-baseweb="tab"][aria-selected="true"] span {
    color: #111111 !important;
    font-weight: 600 !important;
    border-bottom: 2px solid #111111 !important;
}

.stTabs [data-baseweb="tab-highlight"],
.stTabs [data-baseweb="tab-border"] {
    display: none !important;
}

/* Selectbox, Textarea, and Dropdown Popovers */
html body .stApp div[data-baseweb="select"] > div,
html body .stApp textarea {
    background-color: #F7F7F5 !important;
    border: 1px solid #DCDAD4 !important;
    border-radius: 8px !important;
    color: #111111 !important;
    font-size: 0.9rem !important;
}

html body .stApp div[data-baseweb="select"] span,
html body .stApp div[data-baseweb="select"] div,
html body .stApp div[data-baseweb="select"] svg {
    color: #111111 !important;
    fill: #111111 !important;
}

div[data-baseweb="popover"],
div[data-baseweb="popover"] ul,
div[data-baseweb="popover"] li,
ul[role="listbox"],
li[role="option"] {
    background-color: #FFFFFF !important;
    color: #111111 !important;
}

li[role="option"]:hover {
    background-color: #F2F1ED !important;
}

div[data-baseweb="select"] > div:focus-within,
textarea:focus {
    border-color: #111111 !important;
    box-shadow: none !important;
}

/* Source-code modal dialog light theme protection */
div[role="dialog"],
div[data-testid="stDialog"] > div {
    background-color: #FFFFFF !important;
    color: #222220 !important;
}

div[role="dialog"] h1,
div[role="dialog"] h2,
div[role="dialog"] h3,
div[role="dialog"] p,
div[role="dialog"] span {
    color: #111111 !important;
}

div[role="dialog"] pre,
div[role="dialog"] pre code {
    background-color: #F7F7F5 !important;
    color: #111111 !important;
}

[data-testid="stExpander"] {
    border: 1px solid #E6E5E1 !important;
    border-radius: 8px !important;
    background: #FFFFFF !important;
}

#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stStatusWidget"], [data-testid="stHeaderActionElements"],
header[data-testid="stHeader"] {
    display: none !important;
}

/* Generous 1180px container so 4-column scores stay on a single line */
.block-container {
    padding-top: 2.1rem !important;
    padding-bottom: 4rem !important;
    padding-left: 2.5rem !important;
    padding-right: 2.5rem !important;
    max-width: 1180px !important;
}

hr {
    border: none !important;
    border-top: 1px solid #E6E5E1 !important;
    margin: 1.65rem 0 !important;
}

/* Minimal Header */
.page-header {
    padding-bottom: 0.35rem;
}

.page-title {
    font-size: 2.15rem;
    font-weight: 700;
    letter-spacing: -0.025em;
    color: #111111 !important;
    margin: 0;
    line-height: 1.15;
}

.page-subtitle {
    margin-top: 0.45rem;
    font-size: 0.94rem;
    color: #37352F;
    line-height: 1.45;
}

.page-hint {
    margin-top: 0.22rem;
    font-size: 0.81rem;
    color: #55534E;
}

/* Clean Top Underline Navigation Bar (no radio dots, immune to dark mode) */
.top-nav-bar {
    display: flex;
    flex-direction: row;
    align-items: center;
    gap: 2rem;
    border-bottom: 1px solid #E6E5E1;
    margin-top: 0.95rem;
    margin-bottom: 1.6rem;
}

a.top-tab, a.top-tab:visited {
    display: inline-block;
    padding: 0.45rem 0.1rem 0.65rem 0.1rem;
    font-size: 0.95rem;
    font-weight: 500;
    color: #454440 !important;
    text-decoration: none !important;
    border-bottom: 2px solid transparent;
    margin-bottom: -1px;
    transition: color 0.12s ease, border-color 0.12s ease;
}

a.top-tab:hover {
    color: #111111 !important;
}

a.top-tab.active, a.top-tab.active:visited {
    color: #111111 !important;
    font-weight: 600 !important;
    border-bottom: 2px solid #111111 !important;
}

/* Seamless inline source-code links */
a.code-link, a.code-link:visited {
    color: inherit !important;
    text-decoration: underline !important;
    text-decoration-color: #8A8882 !important;
    text-decoration-thickness: 1.25px !important;
    text-underline-offset: 3px !important;
    border-radius: 3px;
    padding: 0 1px;
    transition: background-color 0.12s ease, text-decoration-color 0.12s ease;
    cursor: pointer;
}

a.code-link:hover {
    color: #111111 !important;
    background-color: #EFECE6 !important;
    text-decoration-color: #111111 !important;
}

/* Punchy Takeaway Banner */
.hero-banner {
    background: #F7F7F5;
    border: 1px solid #ECECE8;
    border-radius: 10px;
    padding: 1.15rem 1.35rem;
    margin-bottom: 1.45rem;
}

.hero-headline {
    font-size: 1.06rem;
    font-weight: 600;
    color: #111111;
    letter-spacing: -0.01em;
    margin-bottom: 0.25rem;
}

.hero-sub {
    font-size: 0.93rem;
    line-height: 1.52;
    color: #222220;
}

/* Open 4-column Big Numbers — Single-line guaranteed */
.stat-strip {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    padding: 0.35rem 0;
    margin-bottom: 0.25rem;
}

@media (max-width: 960px) {
    .stat-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1.1rem 0; }
}

.stat-cell {
    padding: 0.3rem 1rem;
    border-right: 1px solid #E6E5E1;
}

.stat-cell:first-child { padding-left: 0; }
.stat-cell:last-child { border-right: none; padding-right: 0; }

.stat-label {
    font-size: 0.82rem;
    font-weight: 500;
    color: #454440;
    margin-bottom: 0.28rem;
}

.stat-num {
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 1.45rem;
    font-weight: 600;
    letter-spacing: -0.025em;
    color: #111111;
    line-height: 1.2;
    white-space: nowrap;
}

.stat-note {
    margin-top: 0.32rem;
    font-size: 0.82rem;
    color: #454440;
}

/* Section Heading */
.sec-heading {
    font-size: 1.02rem;
    font-weight: 600;
    color: #111111;
    letter-spacing: -0.01em;
    margin: 0.1rem 0 0.8rem 0;
}

/* Clean Minimal Table */
.clean-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.9rem;
    color: #222220;
    margin-bottom: 0.5rem;
}

.clean-table th {
    text-align: left;
    font-weight: 600;
    font-size: 0.79rem;
    color: #454440;
    padding: 0.55rem 0.65rem;
    border-bottom: 1px solid #DCDAD4;
    background: #FFFFFF;
}

.clean-table td {
    padding: 0.65rem 0.65rem;
    border-bottom: 1px solid #ECECE8;
    vertical-align: top;
    line-height: 1.45;
    color: #222220;
}

.clean-table tr:hover td {
    background: #FAFAF9;
}

.clean-table td.mono-cell {
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 0.85rem;
    color: #111111;
    white-space: nowrap;
}

/* Detail Card */
.detail-card {
    background: #F7F7F5;
    border: 1px solid #ECECE8;
    border-radius: 10px;
    padding: 1.1rem 1.25rem;
    margin-top: 0.65rem;
}

.detail-head {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 0.5rem;
    padding-bottom: 0.5rem;
    margin-bottom: 0.5rem;
    border-bottom: 1px solid #E4E3DF;
}

.detail-title {
    font-size: 0.96rem;
    font-weight: 600;
    color: #111111;
}

.detail-badge {
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 0.8rem;
    color: #454440;
}

.detail-pills {
    display: flex;
    gap: 0.5rem;
    flex-wrap: wrap;
    margin-bottom: 0.55rem;
}

.detail-pill {
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 0.76rem;
    background: #FFFFFF;
    color: #222220;
    padding: 0.18rem 0.52rem;
    border-radius: 5px;
    border: 1px solid #E4E3DF;
}

.detail-desc {
    font-size: 0.9rem;
    line-height: 1.5;
    color: #222220;
}

.code-block-mono {
    margin-top: 0.65rem;
    padding: 0.7rem 0.85rem;
    background: #FFFFFF;
    border: 1px solid #E4E3DF;
    border-radius: 6px;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 0.79rem;
    color: #111111;
    line-height: 1.65;
    overflow-x: auto;
}

.kv-table {
    border-top: 1px solid #E6E5E1;
}

.kv-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.65rem 0.2rem;
    border-bottom: 1px solid #ECECE8;
    font-size: 0.9rem;
}

.kv-k { color: #454440; }
.kv-v { font-weight: 500; color: #111111; font-size: 0.88rem; }
</style>
"""
    st.markdown(css, unsafe_allow_html=True)


def render_page_header(results: dict[str, Any], active_tab: str) -> None:
    from app.code_refs import code_link

    ds = results["dataset"]
    prep = results["preprocessing"]
    lines_link = code_link(f"{ds['lines'] / 1_000_000:.2f}M BlueGene/L log lines", "parsing", active_tab)
    alerts_link = code_link(f"{ds['alerts'] / 1_000:.0f}K alerts", "parsing", active_tab)
    win_link = code_link(f"{prep['windows'] / 1_000:.0f}K windows", "windows", active_tab)

    tabs_html = []
    for slug, label in NAV_ITEMS:
        cls = "top-tab active" if slug == active_tab else "top-tab"
        tabs_html.append(
            f'<a href="?tab={html.escape(slug)}" target="_self" class="{cls}">{html.escape(label)}</a>'
        )

    block = (
        '<div class="page-header">'
        '<h1 class="page-title">Clustering Supercomputer Logs</h1>'
        f'<div class="page-subtitle">{lines_link} &nbsp;&middot;&nbsp; {alerts_link} &nbsp;&middot;&nbsp; {win_link}</div>'
        '<div class="page-hint">Click any underlined term to open its implementation on GitHub.</div>'
        '</div>'
        f'<nav class="top-nav-bar">{"".join(tabs_html)}</nav>'
    )
    st.markdown(block, unsafe_allow_html=True)


def render_callout(headline_html: str, subline_html: str = "") -> None:
    sub_html = f'<div class="hero-sub">{subline_html}</div>' if subline_html else ""
    block = (
        '<div class="hero-banner">'
        f'<div class="hero-headline">{headline_html}</div>'
        f'{sub_html}'
        '</div>'
    )
    st.markdown(block, unsafe_allow_html=True)


def render_stat_strip(items: list[dict[str, Any]]) -> None:
    cells = []
    for item in items:
        label_html = item["label"] if item.get("raw_label") else html.escape(item["label"])
        note_val = item.get("note", "")
        note_html = (
            f'<div class="stat-note">{note_val if item.get("raw_note") else html.escape(note_val)}</div>'
            if note_val
            else ""
        )
        cells.append(
            '<div class="stat-cell">'
            f'<div class="stat-label">{label_html}</div>'
            f'<div class="stat-num">{html.escape(item["value"])}</div>'
            f'{note_html}'
            '</div>'
        )
    st.markdown(f'<div class="stat-strip">{"".join(cells)}</div>', unsafe_allow_html=True)


def render_clean_table(
    headers: list[str],
    rows: list[list[Any]],
    mono_cols: set[int] | None = None,
    raw_cols: set[int] | None = None,
) -> None:
    mono_cols = mono_cols or set()
    raw_cols = raw_cols or set()
    th_html = "".join(f"<th>{html.escape(str(h))}</th>" for h in headers)
    tr_list = []
    for r in rows:
        tds = []
        for idx, val in enumerate(r):
            cls = ' class="mono-cell"' if idx in mono_cols else ""
            cell_content = str(val) if idx in raw_cols else html.escape(str(val))
            tds.append(f"<td{cls}>{cell_content}</td>")
        tr_list.append(f"<tr>{''.join(tds)}</tr>")
    table_html = (
        f'<table class="clean-table"><thead><tr>{th_html}</tr></thead>'
        f'<tbody>{"".join(tr_list)}</tbody></table>'
    )
    st.markdown(table_html, unsafe_allow_html=True)


def style_monochrome_chart(fig: go.Figure, height: int = 350) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(
            family='-apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif',
            size=12,
            color="#222220",
        ),
        title_font=dict(
            family='-apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif',
            size=13,
            color="#111111",
        ),
        height=height,
        margin=dict(l=10, r=12, t=42, b=14),
        legend=dict(
            bgcolor="#F7F7F5",
            bordercolor="#E6E5E1",
            borderwidth=1,
            font=dict(size=11, color="#222220"),
        ),
    )
    fig.update_xaxes(
        showgrid=True,
        gridcolor="#EFECE6",
        linecolor="#DCDAD4",
        zerolinecolor="#DCDAD4",
        tickfont=dict(color="#37352F", size=11),
        title_font=dict(color="#37352F", size=11),
    )
    fig.update_yaxes(
        showgrid=False,
        linecolor="#DCDAD4",
        zerolinecolor="#DCDAD4",
        tickfont=dict(color="#222220", size=11),
        title_font=dict(color="#37352F", size=11),
    )
    return fig
