"""Streamlit demo for the BGL log mining project. UI text is Indonesian; every number is read from files."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))  # works on a fresh clone without `pip install -e .`

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from bgllog.infer import UNSEEN, analyze, load_artifacts, match_patterns
from bgllog.io import load_config

PAGES = ["Ringkasan", "Eksplorasi Data", "Penjelajah Klaster", "Pola", "Coba Model", "Tentang & Batasan"]
EDA_FIGURES = {
    "Rasio baris alert": "eda_alert_ratio.png",
    "Tag alert": "eda_alert_tags.png",
    "Gerombolan (burst) alert": "eda_alert_bursts.png",
    "Baris per hari": "eda_lines_per_day.png",
    "Komponen": "eda_component.png",
    "Level vs alert": "eda_level_by_alert.png",
    "Node teratas": "eda_top_nodes.png",
    "Panjang pesan": "eda_msg_length.png",
    "Frekuensi template": "prep_template_frequency.png",
    "Event tak dikenal (UNK) per split": "prep_unk_ratio.png",
    "Rasio jendela ber-alert per split": "prep_window_alert_ratio.png",
}


@st.cache_resource(show_spinner="Memuat model...")
def artifacts():
    return load_artifacts(ROOT)


@st.cache_data
def read_json(path: str):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


@st.cache_data
def read_text(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


@st.cache_data
def umap_frame() -> pd.DataFrame:
    data = np.load(ROOT / "artifacts" / "clusters" / "umap_sample.npz")
    return pd.DataFrame({
        "UMAP 1": data["coordinates"][:, 0], "UMAP 2": data["coordinates"][:, 1],
        "Klaster": data["cluster"].astype(str), "Alert": np.where(data["has_alert"], "Ada alert", "Tanpa alert"),
        "Tag": data["alert_tag"].astype(str),
    })


def number(value: float, digits: int = 0) -> str:
    """Indonesian number format: dot for thousands, comma for decimals."""
    return f"{value:,.{digits}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def percent(value: float, digits: int = 1) -> str:
    return number(100 * value, digits) + "%"


def page_overview() -> None:
    results = read_json("reports/results.json")
    data, dl = results["dataset"], results["dl"]
    chosen = results["evaluation"]["selected_model"]
    st.title("Penambangan Log Superkomputer Blue Gene/L")
    st.caption("Proyek akhir Data Mining: teks log mentah → urutan event → embedding → klaster dan pola.")
    cols = st.columns(4)
    cols[0].metric("Baris log", number(data["n_lines"]))
    cols[1].metric("Baris alert", percent(data["alert_line_ratio"], 2))
    cols[2].metric("Template event", number(data["n_templates"]))
    cols[3].metric("Jendela", number(data["n_windows"]))
    st.subheader("Alur pemrosesan")
    st.graphviz_chart("""digraph { rankdir=LR; node [shape=box, style=rounded, fontsize=13];
        "Log mentah" -> "Template (Drain3)" -> "Jendela" -> "LSTM / GRU" -> "Embedding" -> "Klaster (K-Means)";
        "Jendela" -> "Pola sebelum alert"; }""")
    st.subheader("Hasil utama pada data uji")
    deep = next(r for r in results["clustering"]
                if r["representation"] == chosen and r["algorithm"] == "MiniBatchKMeans")
    anomaly = next(r for r in results["evaluation"]["anomaly_score"]
                   if r["scorer"] == chosen and r["split"] == "test" and r["subset"] == "unk_free")
    cols = st.columns(4)
    cols[0].metric(f"Top-1 {chosen.upper()}", percent(dl[chosen]["test"]["top1"]))
    cols[1].metric("Top-1 tebakan bigram", percent(dl["baselines"]["bigram_top1"]))
    cols[2].metric("NMI klaster vs tag alert", number(deep["nmi_alert_tag"], 3))
    cols[3].metric("AUROC skor loss (tanpa UNK)", number(anomaly["auroc"], 3))
    st.warning("Hasilnya jujur dan terbatas: model sekuens setara dengan tebakan sederhana, kesesuaian klaster "
               "dengan tag alert lemah, dan sistem ini **tidak** memprediksi kegagalan.")


def page_eda() -> None:
    st.title("Eksplorasi Data")
    choice = st.selectbox("Pilih gambar", list(EDA_FIGURES))
    path = ROOT / "reports" / "figures" / EDA_FIGURES[choice]
    if path.is_file():
        st.image(str(path), width="stretch")
    else:
        st.error(f"Gambar tidak ditemukan: {path.name}")


def show_profile(cluster: int) -> None:
    profile = artifacts().profiles.get(cluster)
    if profile is None:
        st.info(f"Klaster {cluster} tidak berisi jendela data uji, jadi belum punya profil.")
        return
    unk = read_json("artifacts/demo_samples.json")["cluster_unk_share"].get(str(cluster), 0.0)
    cols = st.columns(3)
    cols[0].metric("Jumlah jendela uji", number(profile["size"]))
    cols[1].metric("Jendela ber-alert", percent(profile["alert_window_rate"]))
    cols[2].metric("Token tak dikenal", percent(unk))
    if unk > 0.5:
        st.warning("Sebagian besar isi klaster ini adalah event tak dikenal (UNK). "
                   "Daftar event di bawah hanya mewakili bagian yang dikenal.")
    st.markdown("**Tag alert terbanyak** (NONE = tanpa alert)")
    st.dataframe(pd.DataFrame(profile["top_alert_tags"]).rename(columns={"tag": "Tag", "count": "Jumlah"}),
                 hide_index=True)
    st.markdown("**Event paling sering**")
    st.dataframe(pd.DataFrame(profile["top_events_by_frequency"])[["template", "count", "frequency"]]
                 .rename(columns={"template": "Template", "count": "Jumlah", "frequency": "Porsi"}),
                 hide_index=True, width="stretch")
    with st.expander("Jendela perwakilan (urutan event)"):
        events = [item["template"] for item in profile["representative_events"]]
        st.code("\n".join(events) if events else "(seluruhnya event tak dikenal)", language=None)


def page_clusters() -> None:
    st.title("Penjelajah Klaster")
    frame = umap_frame()
    color = st.radio("Warnai berdasarkan", ["Klaster", "Alert"], horizontal=True)
    st.caption(f"Sampel {number(len(frame))} jendela data uji, diproyeksikan ke 2 dimensi dengan UMAP. "
               "Banyak jendela identik saling menumpuk di satu titik. Klik satu titik atau pilih klaster di bawah.")
    figure = px.scatter(frame, x="UMAP 1", y="UMAP 2", color=color, custom_data=["Klaster"],
                        hover_data=["Klaster", "Tag"], height=560, render_mode="webgl",
                        color_discrete_map={"Ada alert": "#E45756", "Tanpa alert": "#4C78A8"},
                        color_discrete_sequence=px.colors.qualitative.Dark24,
                        category_orders={"Klaster": sorted(frame["Klaster"].unique(), key=int)})
    figure.update_traces(marker={"size": 4})
    event = st.plotly_chart(figure, on_select="rerun", selection_mode="points", key="umap")
    profiles = artifacts().profiles
    clusters = sorted(profiles, key=lambda c: -profiles[c]["size"])  # largest first
    points = event.selection.points if event else []
    clicked = int(points[0]["customdata"][0]) if points else None
    if clicked is not None and clicked != st.session_state.get("last_clicked"):
        st.session_state["last_clicked"] = clicked
        if clicked in clusters:
            st.session_state["cluster"] = clicked
    cluster = st.selectbox("Klaster", clusters, key="cluster")
    show_profile(cluster)


def page_patterns() -> None:
    st.title("Pola Sebelum Alert")
    patterns = read_json("reports/results.json")["patterns"]
    st.caption(f"Ditambang dari {patterns['n_prealert_windows']} jendela sebelum alert dan "
               f"{patterns['n_control_windows']} jendela kontrol. Karena seimbang, lift maksimum 2. "
               "Pola adalah asosiasi, bukan sebab-akibat.")
    rules_tab, sequence_tab = st.tabs(["Aturan asosiasi", "Pola berurutan"])
    with rules_tab:
        rules = artifacts().rules
        left, right = st.columns(2)
        min_lift = left.slider("Lift minimum", 1.0, 2.0, 1.2, 0.05)
        min_support = right.slider("Support minimum", 0.0, float(rules["support"].max()), 0.0, 0.005, format="%.3f")
        shown = rules[(rules["lift"] >= min_lift - 1e-9) & (rules["support"] >= min_support)]
        st.write(f"{len(shown)} aturan")
        st.dataframe(shown[["antecedent_templates", "support", "confidence", "lift"]].rename(columns={
            "antecedent_templates": "Jika jendela memuat", "support": "Support",
            "confidence": "Confidence", "lift": "Lift"}), hide_index=True, width="stretch")
        if len(shown):
            top = shown.nlargest(10, "support").reset_index(drop=True)
            top["Aturan"] = [f"#{i + 1}" for i in top.index]
            st.plotly_chart(px.bar(top, x="Aturan", y="support", hover_data=["antecedent_templates", "lift"],
                                   title="10 aturan dengan support terbesar", labels={"support": "Support"}))
    with sequence_tab:
        sequences = artifacts().sequences
        min_pre = st.slider("Support minimum pada jendela pra-alert", float(sequences["support_pre"].min()),
                            float(sequences["support_pre"].max()), float(sequences["support_pre"].min()),
                            format="%.3f")
        shown = sequences[sequences["support_pre"] >= min_pre - 1e-9]
        st.write(f"{len(shown)} pola")
        st.dataframe(shown[["templates", "support_pre", "support_ctrl", "ratio"]].rename(columns={
            "templates": "Urutan event", "support_pre": "Support pra-alert",
            "support_ctrl": "Support kontrol", "ratio": "Rasio"}), hide_index=True, width="stretch")
        st.caption("Rasio memakai batas bawah 0,001 untuk support kontrol, jadi nilai besar berarti "
                   "pola hampir tidak muncul di kontrol.")


def page_try() -> None:
    st.title("Coba Model")
    size = artifacts().cfg["windows"]["size"]
    source = st.radio("Sumber data", ["Contoh dari data uji", "Tempel atau unggah log"], horizontal=True)
    truth = None
    if source == "Contoh dari data uji":
        samples = read_json("artifacts/demo_samples.json")["samples"]
        index = st.selectbox("Contoh", range(len(samples)), format_func=lambda i: (
            f"{i + 1}. jendela {samples[i]['window_id']} "
            f"({'alert ' + samples[i]['alert_tag'] if samples[i]['has_alert'] else 'tanpa alert'})"))
        truth = samples[index]
        text = "\n".join(truth["lines"])
        with st.expander("Baris log mentah"):
            st.code(text, language=None)
    else:
        upload = st.file_uploader("Unggah berkas .log atau .txt", type=["log", "txt"])
        pasted = st.text_area(f"Atau tempel minimal {size} baris log BGL", height=240)
        text = upload.getvalue().decode("utf-8", errors="replace") if upload else pasted
        if not text.strip():
            st.info("Tempel baris log atau unggah berkas untuk memulai.")
            return
    try:
        result = analyze(text, artifacts())
    except ValueError as error:
        st.error(str(error))
        return
    if result["n_rejected"]:
        st.warning(f"{result['n_rejected']} baris dilewati karena formatnya tidak dikenali.")
    if result["n_unused_tail"]:
        st.caption(f"{result['n_unused_tail']} baris terakhir tidak membentuk jendela penuh.")
    windows = result["windows"]
    chosen = 0
    if len(windows) > 1:
        chosen = st.selectbox("Pilih jendela", range(len(windows)), format_func=lambda i: (
            f"Jendela {i + 1}: baris {windows[i]['start'] + 1}-{windows[i]['end']} → "
            f"klaster {windows[i]['cluster']}"))
    window = windows[chosen]
    span = slice(window["start"], window["end"])
    events = result["event_ids"][span]
    tokens = result["tokens"][span]

    profile = artifacts().profiles.get(window["cluster"])
    cols = st.columns(3)
    cols[0].metric("Klaster", window["cluster"])
    cols[1].metric("Jarak ke pusat klaster", number(window["distance"], 2))
    cols[2].metric("Event tak dikenal", percent(window["unk_share"], 0))
    if profile:
        explanation = (f"Urutan {size} event ini paling mirip dengan klaster {window['cluster']}. Pada data uji, "
                       f"{percent(profile['alert_window_rate'])} jendela di klaster itu mengandung alert. "
                       "Ini gambaran kemiripan, bukan prediksi kegagalan.")
    else:
        explanation = f"Urutan ini masuk klaster {window['cluster']}, yang tidak punya jendela pada data uji."
    st.info(explanation)
    if window["unk_share"] > 0.5:
        st.warning("Lebih dari separuh event di jendela ini tidak dikenal model, jadi hasil klasternya "
                   "kurang bermakna.")
    if truth:
        label = f"ada alert ({truth['alert_tag']})" if truth["has_alert"] else "tanpa alert"
        st.caption(f"Label asli dataset (hanya untuk perbandingan, tidak dipakai model): {label}.")

    st.subheader("Hasil parsing")
    table = pd.DataFrame(result["rows"][span.start:span.stop])
    table["ID event"] = [str(e) if e != UNSEEN else "-" for e in events]
    table["Status"] = np.where(tokens == 1, "UNK", "dikenal")
    table["Template"] = [artifacts().templates.get(int(e), "(tidak ada template yang cocok)") for e in events]
    view = table[["line_no", "component", "level", "ID event", "Status", "Template", "content", "node"]].rename(
        columns={"line_no": "Baris", "component": "Komponen", "level": "Level", "content": "Pesan", "node": "Node"})
    st.dataframe(view.style.apply(
        lambda row: ["background-color: #ffd6a5; color: black" if row["Status"] == "UNK" else ""] * len(row),
        axis=1), hide_index=True, width="stretch")

    st.subheader("Klaster yang dipilih")
    show_profile(window["cluster"])

    st.subheader("Pola yang cocok")
    rules, sequences = match_patterns(events, artifacts())
    if rules.empty and sequences.empty:
        st.write("Tidak ada pola pra-alert hasil penambangan yang muncul di jendela ini.")
    if not rules.empty:
        st.markdown(f"**{len(rules)} aturan asosiasi**")
        st.dataframe(rules[["antecedent_templates", "confidence", "lift"]].head(10).rename(columns={
            "antecedent_templates": "Event dalam aturan", "confidence": "Confidence", "lift": "Lift"}),
            hide_index=True, width="stretch")
    if not sequences.empty:
        st.markdown(f"**{len(sequences)} pola berurutan**")
        st.dataframe(sequences[["templates", "support_pre", "support_ctrl"]].head(10).rename(columns={
            "templates": "Urutan event", "support_pre": "Support pra-alert",
            "support_ctrl": "Support kontrol"}), hide_index=True, width="stretch")


def page_about() -> None:
    st.title("Tentang & Batasan")
    st.markdown(read_text("docs/limitations.md"))
    st.subheader("Referensi")
    st.markdown(read_text("docs/references.md").split("## A.", 1)[1].split("### What each", 1)[0]
                .split("\n", 1)[1])
    st.caption("Dataset: Loghub (Zhu dkk., ISSRE 2023); log BGL berasal dari Oliner & Stearley (DSN 2007).")
    st.subheader("Tim")
    team = load_config()["app"]["team"]
    st.markdown("\n".join(f"- {name}" for name in team) if team else "Nama anggota belum diisi.")


def main() -> None:
    st.set_page_config(page_title="BGL Log Mining", layout="wide")
    requested = st.query_params.get("page")
    start = int(requested) if requested and requested.isdigit() and int(requested) < len(PAGES) else 0
    page = st.sidebar.radio("Halaman", PAGES, index=start)
    handlers = [page_overview, page_eda, page_clusters, page_patterns, page_try, page_about]
    try:
        handlers[PAGES.index(page)]()
    except FileNotFoundError as error:
        st.error(f"Berkas artefak tidak ditemukan: {error}")


main()
