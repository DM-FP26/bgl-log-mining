"""Build the S10 progress deck: 15 slides, dark navy theme, numbers from reports/.

Run from the repo root:  .venv/bin/python scripts/s10_build_slides.py
Reads: reports/results.json, reports/tables/{eval_cluster_families,eval_tag_separation,
cluster_profiles,association_rules}.csv, configs/{slides,cluster_names}.yaml,
reports/figures/*.png.  Writes: reports/slides/progress-fp.pptx
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import yaml
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/slides/progress-fp.pptx"

R = json.loads((ROOT / "reports/results.json").read_text(encoding="utf-8"))
CFG = yaml.safe_load((ROOT / "configs/slides.yaml").read_text(encoding="utf-8"))
CN = yaml.safe_load((ROOT / "configs/cluster_names.yaml").read_text(encoding="utf-8"))
FIG = ROOT / "reports/figures"
TAB = ROOT / "reports/tables"


def _csv(name: str) -> list[dict]:
    with open(TAB / name, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


D = R["dataset"]
DQ = R["dirty_data"]
PRE = R["preprocessing"]
DL = R["dl"]
BL = DL["baselines"]["detail"]
PAT = R["patterns"]
CL = R["clustering_summary"]["metrics"]
BEST = R["clustering_summary"]["best_deep_representation"]
PRIMARY = next(row for row in CL if row["representation"] == BEST and row["algorithm"] == "MiniBatchKMeans")
PRIMARY_K = int(PRIMARY["k"])
EV = R["evaluation"]
FAM = _csv("eval_cluster_families.csv")
TAGSEP = _csv("eval_tag_separation.csv")
PROFILES = {int(r["cluster"]): r for r in _csv("cluster_profiles.csv")}

SPAN_DAYS = 214.7
SHORT_FAM = {
    "Kebisingan / Event Baru (UNK)": "Kebisingan / event baru (UNK)",
    "Aktivitas Rutin & Pesan Kosong": "Aktivitas rutin & pesan kosong",
    "Error Hardware / Memori Terkoreksi": "Error hardware ter-koreksi",
    "Kegagalan Aplikasi & I/O": "Kegagalan aplikasi & I/O",
    "Kejadian Serius (Alert Tinggi)": "Kejadian serius (alert tinggi)",
    "Gangguan Node, Konfigurasi & Interupsi": "Gangguan node & interupsi",
}
RULES = _csv("association_rules.csv")

# ---------------------------------------------------------------- design system
BG = RGBColor(0x0F, 0x24, 0x36)
CARD = RGBColor(0x16, 0x33, 0x48)
BORDER = RGBColor(0x1E, 0x4A, 0x63)
MINT = RGBColor(0x5E, 0xCB, 0xC0)
BAR = RGBColor(0x14, 0x80, 0x7A)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
MUTED = RGBColor(0xA9, 0xB8, 0xC5)
PLATE = RGBColor(0xF4, 0xF7, 0xF9)
NAVY = RGBColor(0x0F, 0x24, 0x36)
NAVY_SOFT = RGBColor(0x5B, 0x67, 0x70)

HEAD_FONT = "Cambria"
BODY_FONT = "Calibri"
M = 0.75
W = 11.8
TOTAL = 15


def idn(v, digits: int = 0) -> str:
    return f"{v:,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def pct(v: float, digits: int = 2) -> str:
    return idn(100 * v, digits) + "%"


def tb(slide, x, y, w, h):
    tf = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)).text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    return tf


def par(tf, text, size, color=WHITE, bold=False, font=BODY_FONT, first=False, space=0,
        spacing=1.12, align=None):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    if align is not None:
        p.alignment = align
    p.space_after = Pt(space)
    p.line_spacing = spacing
    r = p.add_run()
    r.text = text
    r.font.name = font
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    return p


def flat(shape):
    style = shape._element.find(qn("p:style"))
    if style is not None:
        shape._element.remove(style)
    shape.shadow.inherit = False
    return shape


def rect(slide, x, y, w, h, fill, radius=None):
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if radius:
        sh.adjustments[0] = radius
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    sh.line.fill.background()
    return flat(sh)


def hair(slide, x, y, w, color=BORDER):
    rect(slide, x, y, w, 0.012, color)


def card(slide, x, y, w, h, fill=CARD, radius=0.06):
    return rect(slide, x, y, w, h, fill, radius)


def blank(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    rect(slide, 0, 0, prs.slide_width / 914400, prs.slide_height / 914400, BG)
    return slide


def header(slide, kicker, title):
    par(tb(slide, M, 0.38, W, 0.3), kicker.upper(), 11, MINT, True, first=True)
    tf = tb(slide, M, 0.68, W, 0.8)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    par(tf, title, 30, WHITE, True, HEAD_FONT, first=True, spacing=1.0)


def footer(slide, n):
    tf = tb(slide, 11.9, 7.02, 0.7, 0.3)
    par(tf, f"{n} / {TOTAL}", 10, MUTED, first=True, align=PP_ALIGN.RIGHT)


def notes(slide, speaker, text):
    slide.notes_slide.notes_text_frame.text = f"Pembicara: {speaker}\n{text}"


def kpi(slide, x, y, w, value, label, size=30, box=True, h=1.15):
    if box:
        card(slide, x, y, w, h)
    tf = tb(slide, x + 0.22, y + 0.2, w - 0.4, 0.55)
    par(tf, value, size, MINT, True, HEAD_FONT, first=True, spacing=1.0)
    tf = tb(slide, x + 0.24, y + 0.2 + 0.52, w - 0.4, 0.4)
    par(tf, label, 11.5, MUTED, first=True, spacing=1.0)


def grid(slide, rows, x, y, w, fracs, row_h, size: float = 11, head: float = 9.5, first_muted=True,
         align_right=(), bold_cols=()):
    widths = [w * f for f in fracs]
    top = y
    for i, row in enumerate(rows):
        cx = x
        for j, cell in enumerate(row):
            inner = widths[j] - 0.12
            tf = tb(slide, cx, top + (row_h - 0.26) / 2, inner, 0.26)
            if i == 0:
                color, weight, font_size = MINT, True, head
            elif j in bold_cols:
                color, weight, font_size = WHITE, True, size
            elif j == 0 and first_muted:
                color, weight, font_size = MUTED, False, size
            else:
                color, weight, font_size = WHITE, False, size
            par(tf, str(cell), font_size, color, weight, first=True, spacing=1.0,
                align=PP_ALIGN.RIGHT if j in align_right else None)
            cx += widths[j]
        hair(slide, x, top + row_h, w)
        top += row_h
    return top


def plate(slide, fig_name, x, y, w, h, pad=0.14):
    card(slide, x, y, w, h, PLATE, radius=0.03)
    path = FIG / f"{fig_name}.png"
    ow, oh = Image.open(path).size
    bw, bh = w - 2 * pad, h - 2 * pad
    scale = min(bw / ow, bh / oh)
    iw, ih = ow * scale, oh * scale
    slide.shapes.add_picture(str(path), Inches(x + (w - iw) / 2), Inches(y + (h - ih) / 2),
                             Inches(iw), Inches(ih))


def bullets(slide, items, x, y, w, h, size=12.5, gap=6):
    tf = tb(slide, x, y, w, h)
    for i, item in enumerate(items):
        par(tf, "· " + item, size, WHITE, first=(i == 0), space=gap, spacing=1.15)


def arrow(slide, x, y, w=0.26, h=0.2, color=MINT):
    sh = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = color
    sh.line.fill.background()
    return flat(sh)


# ---------------------------------------------------------------- slides 1-4
def slide_cover(prs):
    slide = blank(prs)
    par(tb(slide, M, 0.38, 7.2, 0.3), f"KELOMPOK 5 · {CFG['course'].upper()} · 2026", 11, MINT, True, first=True)
    tf = tb(slide, M, 1.0, 7.3, 3.0)
    par(tf, "Klasterisasi dan Penambangan Pola pada Log Superkomputer Blue Gene/L",
        30, WHITE, True, HEAD_FONT, first=True, spacing=1.06)
    par(tb(slide, M, 4.05, 7.0, 0.35), "Laporan Progres Final Project", 13, MUTED, first=True)
    for i, (k, v) in enumerate((("DATASET", f"BGL Loghub · {idn(D['n_lines'])} baris"),
                                ("MODEL", "Drain3 + LSTM/GRU · K-Means"))):
        tf = tb(slide, M, 4.55 + i * 0.3, 7.0, 0.3)
        p = par(tf, k + "  ", 10, MINT, True, first=True, spacing=1.0)
        r = p.add_run()
        r.text = v
        r.font.name = BODY_FONT
        r.font.size = Pt(10.5)
        r.font.color.rgb = MUTED

    card(slide, 8.5, 0.85, 4.1, 5.65, WHITE, radius=0.04)
    par(tb(slide, 8.75, 1.05, 3.6, 0.35), "Anggota", 13, NAVY, True, first=True)
    tags = ["pipeline", "EDA", "GPU", "pola", "klaster"]
    for i, m in enumerate(CFG["team"]):
        y = 1.6 + i * 0.95
        badge = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(8.75), Inches(y), Inches(0.36), Inches(0.36))
        badge.fill.solid()
        badge.fill.fore_color.rgb = MINT
        badge.line.fill.background()
        flat(badge)
        tfb = badge.text_frame
        tfb.margin_left = tfb.margin_right = tfb.margin_top = tfb.margin_bottom = 0
        tfb.vertical_anchor = MSO_ANCHOR.MIDDLE
        par(tfb, str(i + 1), 11, WHITE, True, first=True, align=PP_ALIGN.CENTER, spacing=1.0)
        par(tb(slide, 9.3, y - 0.03, 3.1, 0.3), m["name"], 11, NAVY, True, first=True, spacing=1.0)
        tf = tb(slide, 9.3, y + 0.23, 3.1, 0.3)
        p = par(tf, m["nrp"], 8.5, NAVY_SOFT, first=True, spacing=1.0)
        r = p.add_run()
        r.text = "  ·  " + tags[i]
        r.font.name = BODY_FONT
        r.font.size = Pt(8.5)
        r.font.color.rgb = NAVY_SOFT
    footer(slide, 1)
    notes(slide, "Nafi", "Perkenalkan tim, sebut bahwa presentasi ini fokus pada progres sampai tahap klasterisasi dan penamaan klaster.")


def slide_team(prs, n):
    slide = blank(prs)
    header(slide, "Tim", "Pembagian tugas")
    roles = ["pipeline, pra-pemrosesan, model", "EDA, audit data, visualisasi",
             "pelatihan GPU, hasil model", "penambangan pola, validasi waktu",
             "klasterisasi, visualisasi, laporan"]
    tags = ["PIPELINE", "EDA", "GPU", "POLA", "KLASTER"]
    for i, m in enumerate(CFG["team"]):
        y = 1.55 + i * 0.92
        card(slide, M, y, W, 0.84)
        par(tb(slide, M + 0.25, y + 0.16, 3.4, 0.3), m["name"], 14, WHITE, True, first=True, spacing=1.0)
        par(tb(slide, M + 0.25, y + 0.46, 3.4, 0.26), m["nrp"], 10.5, MUTED, first=True, spacing=1.0)
        par(tb(slide, M + 4.1, y + 0.3, 4.6, 0.3), roles[i], 12.5, MUTED, first=True, spacing=1.0)
        par(tb(slide, 10.0, y + 0.3, 2.2, 0.3), tags[i], 10.5, MINT, True, first=True, spacing=1.0,
            align=PP_ALIGN.RIGHT)
    par(tb(slide, M, 6.35, W, 0.3),
        "Setiap alur punya keluaran yang bisa diperiksa: kode, tabel, atau gambar.", 11.5, MUTED, first=True)
    footer(slide, n)
    notes(slide, "Nafi", "Sebut lima alur dan pemiliknya. Tiap alur punya keluaran yang bisa ditunjukkan.")


def slide_background(prs, n):
    slide = blank(prs)
    header(slide, "Latar belakang", "Kenapa log ini perlu dikelompokkan")
    blocks = [
        ("Masalah", "4,7 juta baris teks tidak terstruktur. Analisis manual lambat dan rawan false alarm. "
                    "Satu jam log bisa berisi ribuan pesan yang berulang."),
        ("Urgensi", "Operator butuh pengelompokan otomatis supaya jenis gangguan berulang cepat dipetakan. "
                    "Tanpa itu, pesan yang sama dibaca ulang setiap kejadian."),
        ("Tujuan", "Mengelompokkan perilaku tanpa label sebagai dasar triase insiden otomatis. "
                   "Fokusnya memetakan jenis masalah, bukan memprediksi kegagalan."),
    ]
    for i, (head, body) in enumerate(blocks):
        x = M + i * 4.0
        card(slide, x, 1.6, 3.72, 1.95)
        par(tb(slide, x + 0.24, 1.82, 3.2, 0.3), head, 13, MINT, True, first=True, spacing=1.0)
        tf = tb(slide, x + 0.24, 2.18, 3.24, 1.2)
        par(tf, body, 12.5, WHITE, first=True, spacing=1.2)
    for i, (value, label) in enumerate(((idn(D["n_lines"]), "baris log"),
                                        (pct(D["alert_line_ratio"]), "baris berlabel alert"),
                                        (idn(D["n_distinct_alert_tags"]), "tag alert"),
                                        (idn(D["n_distinct_nodes"]), "node"))):
        kpi(slide, M + i * 2.98, 3.9, 2.8, value, label, size=26, h=1.05)
    par(tb(slide, M, 5.45, W, 0.3),
        "Label alert hanya dipakai untuk memeriksa hasil, bukan untuk melatih model.", 11.5, MUTED, first=True)
    footer(slide, n)
    notes(slide, "Nafi", "Tiga blok: masalah, urgensi, tujuan. Tekankan bahwa label bukan input model.")


def slide_raw(prs, n):
    slide = blank(prs)
    header(slide, "Bentuk data", "Satu baris log, enam informasi, tanpa skema")
    card(slide, M, 1.5, W, 3.8, PLATE, radius=0.03)
    path = ROOT / "reports/slides/raw-log-example.png"
    ow, oh = Image.open(path).size
    pad = 0.12
    bw, bh = W - 2 * pad, 3.8 - 2 * pad
    scale = min(bw / ow, bh / oh)
    iw, ih = ow * scale, oh * scale
    slide.shapes.add_picture(str(path), Inches(M + (W - iw) / 2), Inches(1.5 + (3.8 - ih) / 2),
                             Inches(iw), Inches(ih))
    par(tb(slide, M, 5.42, W, 0.26),
        "Potongan BGL.log: teks bebas, tanpa kolom tetap, satu baris mencampur enam informasi.",
        10, MUTED, first=True)
    bullets(slide, ["Enam kolom menumpuk dalam satu baris: waktu, node, komponen, level, tag, dan pesan.",
                    "Angka di pesan selalu berubah, jadi pesan identik tidak pernah ditulis dua kali."],
            M, 5.8, W, 0.9, size=12.5)
    footer(slide, n)
    notes(slide, "Nafi", "Tunjukkan satu baris, sebut enam kolom. Tekankan angka yang berubah membuat pesan tidak identik.")


# ---------------------------------------------------------------- slides 5-8
def slide_sota(prs, n):
    slide = blank(prs)
    header(slide, "Studi literatur", "Dua pembanding terdekat dan posisi kami")
    rows = [
        ["Aspek", "Paper 1 · Zhu dkk. 2023", "Paper 2 · Aziz & Munir 2024", "Posisi kami"],
        ["Fokus", "Loghub: benchmark dataset log sistem", "Anomaly detection in logs using deep learning",
         "Klasterisasi jenis masalah log BGL"],
        ["Metode", "Taksonomi log parsing dan benchmark", "WordPiece + BERT encoder, autoencoder, SOM/K-Means",
         "Drain3 + embedding LSTM/GRU, K-Means"],
        ["Data", "19 dataset sistem, termasuk BGL", "BGL dan HDFS", f"BGL penuh, {idn(D['n_lines'])} baris"],
        ["Celah", "Dataset dan klasifikasi anomali umum", "Klasifikasi biner, komputasi berat",
         "Multi-klaster jenis pesan, ringan, interpretatif"],
    ]
    grid(slide, rows, M, 1.55, W, [0.11, 0.27, 0.31, 0.31], 0.9, size=11.5, head=10)
    par(tb(slide, M, 6.2, W, 0.3),
        "Keduanya mengklasifikasi anomali. Kami mengelompokkan jenis masalah tanpa memakai label alert.",
        11.5, MUTED, first=True)
    footer(slide, n)
    notes(slide, "Nazwar", "Satu kalimat per paper, lalu tunjuk kolom posisi kami sebagai celah penelitian.")


def slide_dataset(prs, n):
    slide = blank(prs)
    header(slide, "Dataset", "BGL: 4,7 juta baris log superkomputer")
    span = SPAN_DAYS
    for i, (value, label) in enumerate(((idn(D["n_lines"]), "baris log"),
                                        (pct(D["alert_line_ratio"]), "baris alert"),
                                        (idn(D["n_distinct_alert_tags"]), "tag alert"),
                                        (idn(span, 1), "hari operasional"))):
        kpi(slide, M + i * 2.98, 1.5, 2.8, value, label, size=26, h=1.05)
    plate(slide, "eda_lines_per_day", M, 2.95, 7.6, 3.05)
    card(slide, 8.65, 2.95, 3.9, 3.05)
    par(tb(slide, 8.9, 3.15, 3.4, 0.3), "Kenapa BGL", 13, MINT, True, first=True, spacing=1.0)
    bullets(slide, ["log nyata dari superkomputer", "berlabel alert, 7,34% baris",
                    "dipakai kedua paper pembanding", "proporsi alert cukup kaya untuk diklasterkan"],
            8.9, 3.55, 3.45, 2.2, size=12)
    footer(slide, n)
    notes(slide, "Rayyan", "Sebut sumber, periode, ukuran, lalu alasan memilih BGL.")


def slide_eda(prs, n):
    slide = blank(prs)
    header(slide, "EDA", "Bersih secara sintaks, kotor secara makna")
    for i, (value, label) in enumerate(((idn(D["fatal_level_lines"]), "baris FATAL"),
                                        (idn(DQ["empty_content"]), "pesan kosong"),
                                        (idn(DQ["node_is_dash_NULL_or_UNKNOWN"]), "baris tanpa node"),
                                        (idn(DQ["n_time_gaps_over_1h"]), "jeda lebih dari 1 jam"))):
        kpi(slide, M + i * 2.98, 1.5, 2.8, value, label, size=24, h=1.0)
    plate(slide, "eda_alert_tags", M, 2.8, 5.8, 2.95)
    plate(slide, "eda_level_by_alert", 6.8, 2.8, 5.75, 2.95)
    par(tb(slide, M, 6.05, W, 0.3),
        f"FATAL bukan alert: {idn(D['fatal_level_not_alert'])} dari {idn(D['fatal_level_lines'])} baris FATAL normal.",
        11.5, MUTED, first=True)
    par(tb(slide, 6.8, 6.05, 5.75, 0.3), "Alert bergelombang, kontrol harus cocok waktu.",
        11.5, MINT, True, first=True)
    footer(slide, n)
    notes(slide, "Rayyan", "Dua temuan yang mengubah desain: FATAL bukan alert, dan alert datang bergelombang.")


def slide_prep(prs, n):
    slide = blank(prs)
    header(slide, "Pra-pemrosesan", f"Dari teks bebas ke {idn(PRE['n_templates'])} template")
    steps = [("1", "Masking", "Angka, hex, IP, dan nama node diganti penanda."),
             ("2", "Drain3", f"{idn(PRE['n_unique_messages'])} pesan unik menyusut jadi {idn(PRE['n_templates'])} template."),
             ("3", "Jendela", f"20 event, langkah 10, kosakata {idn(PRE['vocab_size_incl_pad_unk'])} id.")]
    for i, (num, head, body) in enumerate(steps):
        x = M + i * 4.0
        card(slide, x, 1.5, 3.72, 1.6)
        par(tb(slide, x + 0.24, 1.7, 0.6, 0.3), num, 13, MINT, True, first=True, spacing=1.0)
        par(tb(slide, x + 0.24, 1.98, 3.2, 0.3), head, 14, WHITE, True, first=True, spacing=1.0)
        par(tb(slide, x + 0.24, 2.34, 3.24, 0.8), body, 11.5, MUTED, first=True, spacing=1.15)
    rows = [["Split", "Jendela", "Alert", "Token UNK"]]
    for key, label in (("train", "Latih"), ("val", "Validasi"), ("test", "Uji")):
        s = PRE["per_split"][key]
        rows.append([label, idn(s["n_windows"]), pct(s["alert_window_ratio"]), pct(s["unk_ratio"])])
    rows.append(["Total", idn(PRE["n_windows"]), "", ""])
    grid(slide, rows, M, 3.4, 7.4, [0.25, 0.29, 0.22, 0.24], 0.5, size=12, head=10,
         align_right=(1, 2, 3))
    card(slide, 8.5, 3.4, 4.05, 1.85)
    par(tb(slide, 8.75, 3.6, 3.9, 0.3), f"UNK uji: {pct(PRE['per_split']['test']['unk_ratio'])} → {pct(PRE['per_split']['test']['unk_ratio_after_backoff'])}",
        13.5, MINT, True, first=True, spacing=1.0)
    par(tb(slide, 8.75, 4.0, 3.5, 1.1),
        "Drift, bukan bug. Untuk clustering, 127 dari 157 template baru diproyeksikan ke template latih terdekat; evaluasi next-event tetap memakai UNK asli.",
        11.5, MUTED, first=True, spacing=1.15)
    par(tb(slide, M, 6.15, W, 0.3), "Kosakata dihitung dari data latih saja, supaya tidak ada informasi masa depan.",
        11.5, MUTED, first=True)
    footer(slide, n)
    notes(slide, "Rayyan", "Masking, template, jendela. Jelaskan UNK tinggi sebagai konsep drift.")


# ---------------------------------------------------------------- slides 9-13
def slide_pipeline(prs, n):
    slide = blank(prs)
    header(slide, "Alur penelitian", "Pipeline end to end")
    steps = [("Parse", "13 kolom per baris", idn(D["n_lines"]) + " baris"),
             ("Masking + Drain3", "pesan jadi template", idn(PRE["n_templates"]) + " template"),
             ("Jendela + split", "20 event, langkah 10", idn(PRE["n_windows"]) + " jendela"),
             ("LSTM/GRU", "prediksi event ke-20", "241 → 64 → 128"),
             ("Embedding", "rata-rata 20 posisi", "128 angka"),
             ("Klaster", "K-Means, k dipilih", f"{PRIMARY_K} klaster, {EV['alert_coverage']['n_clusters_used']} terisi")]
    bw, gap = 1.72, 0.26
    for i, (head, mid, num) in enumerate(steps):
        x = M + i * (bw + gap)
        card(slide, x, 1.95, bw, 1.5)
        tf = tb(slide, x + 0.1, 2.06, bw - 0.2, 1.28)
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        par(tf, head, 11.5, WHITE, True, first=True, spacing=1.0, align=PP_ALIGN.CENTER)
        par(tf, mid, 9.5, MUTED, space=5, spacing=1.05, align=PP_ALIGN.CENTER)
        par(tf, num, 10.5, MINT, True, spacing=1.05, align=PP_ALIGN.CENTER)
        if i < len(steps) - 1:
            arrow(slide, x + bw + 0.02, 2.6)
    card(slide, M, 4.15, 5.75, 1.75)
    par(tb(slide, M + 0.24, 4.35, 5.2, 0.3), "Cabang: penambangan pola", 13, MINT, True, first=True, spacing=1.0)
    bullets(slide, [f"{idn(PAT['checks']['threshold_steps_rules'][0]['n_itemsets'])} itemset → "
                    f"{idn(PAT['checks']['threshold_steps_rules'][0]['n_rules'])} aturan, "
                    f"{idn(PAT['n_sequential_patterns'])} sekuens",
                    "dibandingkan kontrol 606 jendela yang cocok waktu"],
            M + 0.24, 4.75, 5.2, 1.0, size=11.5)
    card(slide, 6.8, 4.15, 5.75, 1.75)
    par(tb(slide, 7.04, 4.35, 5.2, 0.3), "Keluaran akhir", 13, MINT, True, first=True, spacing=1.0)
    bullets(slide, [f"{PRIMARY_K} klaster bernama dalam {len(CN['families'])} keluarga",
                    "83 aturan pra-alert dan 293 sekuens",
                    "semua angka di reports/results.json"],
            7.04, 4.75, 5.2, 1.0, size=11.5)
    par(tb(slide, M, 6.4, W, 0.3),
        f"Input {idn(D['n_lines'])} baris teks, output {PRIMARY_K} klaster bernama dan 83 aturan.", 11.5, MUTED, first=True)
    footer(slide, n)
    notes(slide, "Nafi", "Telusuri enam kotak, lalu dua cabang keluaran. Sebut bahwa tiap tahap menulis bagiannya sendiri di results.json.")


def slide_model(prs, n):
    slide = blank(prs)
    header(slide, "Model", "Model next-event dan rancangan eksperimen")
    rows = [["Komponen", "Nilai"],
            ["Embedding", "64"],
            ["Hidden state", "128"],
            ["Layer", "2"],
            ["Dropout", "0,2"],
            ["Parameter LSTM", idn(DL["lstm"]["n_params"])],
            ["Parameter GRU", idn(DL["gru"]["n_params"])],
            ["Optimizer / lr", "Adam / 1e-3"],
            ["Batch / early stop", "512 / 3 epoch"]]
    grid(slide, rows, M, 1.55, 5.9, [0.55, 0.45], 0.47, size=12, head=10)
    bullets(slide, ["Tugasnya menebak event ke-20 dari 19 event sebelumnya, di semua posisi.",
                    "Dilatih tanpa label; alert hanya dipakai untuk memeriksa hasil.",
                    "Diuji dua kali: semua jendela dan jendela tanpa UNK."],
            7.1, 1.6, 5.45, 2.4, size=12.5)
    card(slide, 7.1, 3.35, 5.45, 1.75)
    par(tb(slide, 7.34, 3.55, 5.0, 0.3), "Aliran tensor satu jendela", 11.5, MINT, True, first=True, spacing=1.0)
    par(tb(slide, 7.34, 3.9, 5.0, 0.5),
        "20 id → 20×64 → 20×128 → rata-rata → 128", 13.5, WHITE, first=True, spacing=1.1)
    par(tb(slide, 7.34, 4.45, 5.0, 0.5),
        "Embedding 64, hidden 128: cukup kecil untuk kosakata 241 dan 20 posisi.", 11, MUTED, first=True,
        spacing=1.1)
    par(tb(slide, M, 6.0, W, 0.3),
        "Metrik: top-1, top-1 bebas UNK, dan top-1 saat event berubah.", 11.5, MUTED, first=True)
    footer(slide, n)
    notes(slide, "Nafi", "Sebut arsitektur, alasan ukuran kecil, dan bahwa evaluasi dilakukan dua kali.")


def slide_results(prs, n):
    slide = blank(prs)
    header(slide, "Hasil", "Pola kuat, model unggul saat event berubah")
    plate(slide, "pat_top_rules_lift", M, 1.55, 5.9, 4.3)
    top = RULES[0]
    rows = [["Model", "Semua", "Bebas UNK", "Berubah"],
            ["LSTM", pct(DL["lstm"]["test"]["top1"], 1), pct(DL["lstm"]["test_unk_free"]["top1"], 1),
             pct(DL["lstm"]["test_unk_free"]["top1_on_changes"], 1)],
            ["GRU", pct(DL["gru"]["test"]["top1"], 1), pct(DL["gru"]["test_unk_free"]["top1"], 1),
             pct(DL["gru"]["test_unk_free"]["top1_on_changes"], 1)],
            ["Bigram", pct(BL["test_all"]["bigram"]["top1"], 1), pct(BL["test_unk_free"]["bigram"]["top1"], 1),
             pct(BL["test_unk_free"]["bigram"]["top1_on_changes"], 1)],
            ["Repeat-last", pct(BL["test_all"]["repeat_last"]["top1"], 1),
             pct(BL["test_unk_free"]["repeat_last"]["top1"], 1), "0,0%"]]
    grid(slide, rows, 7.0, 1.55, 5.55, [0.34, 0.22, 0.22, 0.22], 0.5, size=11.5, head=10,
         bold_cols=(0,), align_right=(1, 2, 3))
    bullets(slide, [f"Aturan teratas: support {idn(float(top['support']), 4)}, "
                    f"confidence {idn(float(top['confidence']), 4)}, lift {idn(float(top['lift']), 4)}.",
                    "Lift 2,0 adalah batas teoretis karena kelas seimbang.",
                    "Bigram menang di semua jendela; model menang saat event berubah."],
            7.0, 4.05, 5.55, 1.9, size=11.5)
    footer(slide, n)
    notes(slide, "Bima", "Bacakan support, confidence, lift. Lalu tabel: bigram kuat, tetapi kalah saat event berubah.")


def slide_families(prs, n):
    slide = blank(prs)
    header(slide, "Klaster", "Enam keluarga klaster bernama")
    fams = sorted(FAM, key=lambda r: -float(r["share"]))
    max_share = max(float(r["share"]) for r in fams)
    heads = ["Keluarga", "Klaster", "Porsi jendela uji", "", "Alert"]
    xs = [M, 4.3, 5.6, 9.55, 10.65]
    for head, x, w in zip(heads, xs, [3.4, 1.5, 3.7, 1.0, 1.1]):
        if head:
            par(tb(slide, x, 1.42, w, 0.26), head, 10.5, MINT, True, first=True, spacing=1.0)
    for i, fam in enumerate(fams):
        y = 1.75 + i * 0.78
        share = float(fam["share"])
        par(tb(slide, xs[0], y + 0.05, 3.4, 0.3), SHORT_FAM.get(fam["cluster_family"], fam["cluster_family"]),
            12.5, WHITE, True, first=True, spacing=1.0)
        par(tb(slide, xs[1], y + 0.05, 1.5, 0.3), fam["cluster_ids"].replace("#", "").replace(", ", "·"), 10, MUTED, first=True, spacing=1.0)
        rect(slide, xs[2], y + 0.13, 3.55, 0.14, CARD)
        rect(slide, xs[2], y + 0.13, max(0.04, 3.55 * share / max_share), 0.14, BAR)
        par(tb(slide, xs[3], y + 0.05, 1.0, 0.3), pct(share, 1), 11.5, WHITE, first=True, spacing=1.0,
            align=PP_ALIGN.RIGHT)
        par(tb(slide, xs[4], y + 0.05, 1.1, 0.3), pct(float(fam["alert_rate"]), 1), 11.5, MUTED,
            first=True, spacing=1.0, align=PP_ALIGN.RIGHT)
        hair(slide, M, y + 0.58, W)
    top = fams[0]
    top_id = str(top["cluster_ids"]).split(",")[0].strip().lstrip("#")
    par(tb(slide, M, 6.6, W, 0.3),
        f"Klaster #{top_id} sendirian menampung {pct(float(top['share']), 1)} jendela uji, dan "
        f"{pct(float(top['unk_token_share']), 1)} tokennya UNK.", 11.5, MUTED, first=True)
    footer(slide, n)
    notes(slide, "Zaki", "Enam keluarga, urut porsi. Keluarga UNK mendominasi, keluarga serius kecil tapi hampir semua alert.")


def slide_why(prs, n):
    slide = blank(prs)
    header(slide, "Klaster", "Nama diambil dari template dominan, lalu diuji")
    ranked = sorted(PROFILES.values(), key=lambda p: (-float(p["alert_window_rate"]), -int(p["size"])))
    examples = []
    for profile in ranked[:3]:
        cid = int(profile["cluster"])
        top_templates = str(profile.get("top_events", "")).split(" | ")
        evidence = top_templates[0][:64] if top_templates and top_templates[0] else "-"
        examples.append((f"#{cid} {profile['cluster_name']}", f'"{evidence}"',
                         pct(float(profile["alert_window_rate"]), 1)))
    for i, (name, evidence, rate) in enumerate(examples):
        y = 1.5 + i * 1.02
        card(slide, M, y, W, 0.92)
        par(tb(slide, M + 0.24, y + 0.12, 4.0, 0.3), name, 13, WHITE, True, first=True, spacing=1.0)
        par(tb(slide, M + 0.24, y + 0.47, 6.6, 0.3), evidence, 11, MUTED, first=True, spacing=1.0)
        par(tb(slide, 9.4, y + 0.3, 2.9, 0.3), rate + " alert", 13, MINT, True, first=True, spacing=1.0,
            align=PP_ALIGN.RIGHT)
    cov = EV["alert_coverage"]
    loss_rows = [row for row in EV["dl_loss_distribution"] if row["split"] == "test"]
    loss = {row["subset"]: row for row in loss_rows if row["model"] == BEST}
    if not loss:
        loss = {row["subset"]: row for row in loss_rows if row["model"] == "lstm"}
    stats = [(f"{cov['n_clusters_used']} / {PRIMARY_K}", "klaster aktif di uji"),
             (str(cov["n_mostly_alert_clusters"]), "klaster mayoritas alert"),
             (pct(cov["alert_share_in_mostly_alert_clusters"], 2), "cakupan jendela alert"),
             (idn(float(next(r["f1"] for r in TAGSEP if r["alert_tag"] == "KERNTERM")), 2), "F1 tag KERNTERM"),
             (idn(loss["all"]["mean_loss"], 3), f"loss uji {BEST.upper()}")]
    for i, (value, label) in enumerate(stats):
        kpi(slide, M + i * 2.32, 4.7, 2.26, value, label, size=21, h=1.0)
    par(tb(slide, M, 5.95, W, 0.3),
        f"Loss turun ke {idn(loss['unk_free']['mean_loss'], 4)} pada jendela bebas UNK, dan naik bersama "
        f"porsi UNK (r = {idn(loss['all']['corr_with_unk_share'], 2)}).", 11.5, MUTED, first=True)
    par(tb(slide, M, 6.35, W, 0.3),
        f"NMI {idn(float(PRIMARY['nmi_alert_tag']), 3)}: klaster memisahkan jenis pesan, bukan status alert.",
        11.5, MINT, True, first=True)
    footer(slide, n)
    notes(slide, "Zaki", f"Tiga contoh: nama diambil dari template dominan, alert rate sebagai pemeriksaan. "
                         f"Tutup dengan NMI {idn(float(PRIMARY['nmi_alert_tag']), 3)}.")


# ---------------------------------------------------------------- slides 14-15
def slide_plan(prs, n):
    slide = blank(prs)
    header(slide, "Rencana", "Yang selesai dan yang menyusul")
    cols = [
        ("Selesai", ["S00-S02 data dan pra-pemrosesan", "S03 penambangan pola",
                     "S04-S05 training LSTM/GRU", "S06 klasterisasi dan penamaan",
                     "S07 evaluasi dan analisis"]),
        ("Menyusul", ["S08 aplikasi demo", "S09 laporan final", "S11 demo per mahasiswa"]),
        ("Langkah teknis berikutnya", ["perbarui kosakata untuk event baru",
                                       "jendela per node, bukan aliran global",
                                       "uji pada dataset log kedua"]),
    ]
    for i, (head, items) in enumerate(cols):
        x = M + i * 4.0
        card(slide, x, 1.5, 3.72, 2.4)
        par(tb(slide, x + 0.24, 1.7, 3.2, 0.3), head, 12, MINT, True, first=True, spacing=1.0)
        tf = tb(slide, x + 0.24, 2.08, 3.24, 1.7)
        for j, item in enumerate(items):
            par(tf, "· " + item, 10.5, WHITE, first=(j == 0), space=4, spacing=1.1)
    rows = [["Kapan", "Target"]] + [[t["when"], t["what"]] for t in CFG["timeline"]]
    grid(slide, rows, M, 4.2, W, [0.24, 0.76], 0.5, size=11.5, head=10, first_muted=False)
    par(tb(slide, M, 6.45, W, 0.3),
        "Fokus terdekat: aplikasi demo dan laporan final, di atas pipeline yang sudah ada.",
        11, MUTED, first=True)
    footer(slide, n)
    notes(slide, "Zaki", "Sebut yang selesai tanpa mengklaim yang belum ada. Lanjut ke target berikutnya.")


def slide_refs(prs, n):
    slide = blank(prs)
    header(slide, "Referensi", "Dua pembanding dan sumber dataset")
    rows = [["No", "Sitasi", "Sumber"],
            ["[1]", 'J. Zhu, S. He, P. He, J. Liu, and M. R. Lyu, "Loghub: A large collection of system log '
                    'datasets for AI-driven log analytics," Proc. IEEE ISSRE, 2023.', "IEEE, pp. 355-366"],
            ["[2]", 'A. Aziz and K. Munir, "Anomaly detection in logs using deep learning," IEEE Access, '
                    'vol. 12, pp. 176124-176135, 2024.', "IEEE, doi:10.1109/ACCESS.2024.3506332"],
            ["Asal", 'A. Oliner and J. Stearley, "What supercomputers say: A study of five system logs," '
                     'Proc. IEEE/IFIP DSN, 2007.', "IEEE/IFIP, pp. 575-584"]]
    grid(slide, rows, M, 1.55, W, [0.08, 0.68, 0.24], 0.82, size=10, head=10)
    par(tb(slide, M, 5.05, W, 0.3),
        "Paper 1 juga menjadi sumber dataset BGL yang dipakai di penelitian ini.", 11.5, MUTED, first=True)
    footer(slide, n)
    notes(slide, "Nazwar", "Cukup sebut dua jurnal pembanding dan asal dataset.")


def main():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    slide_cover(prs)
    slide_team(prs, 2)
    slide_raw(prs, 3)
    slide_background(prs, 4)
    slide_sota(prs, 5)
    slide_dataset(prs, 6)
    slide_eda(prs, 7)
    slide_prep(prs, 8)
    slide_pipeline(prs, 9)
    slide_model(prs, 10)
    slide_results(prs, 11)
    slide_families(prs, 12)
    slide_why(prs, 13)
    slide_plan(prs, 14)
    slide_refs(prs, 15)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT))
    print(f"slides: {len(prs.slides._sldIdLst)}")
    print(OUT.relative_to(ROOT))
    print(f"size: {OUT.stat().st_size} bytes")


if __name__ == "__main__":
    main()
