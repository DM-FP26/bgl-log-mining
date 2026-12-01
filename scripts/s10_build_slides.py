"""Build the S10 progress deck (12 slides, Indonesian) for the lecturer submission.

Numbers come only from reports/results.json and reports/tables/*.csv; team and
timeline come from configs/slides.yaml. Run from the repo root:
    .venv/bin/python scripts/s10_build_slides.py
"""
from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path

import yaml
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls, qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/slides/progress-fp.pptx"

R = json.loads((ROOT / "reports/results.json").read_text(encoding="utf-8"))
CFG = yaml.safe_load((ROOT / "configs/slides.yaml").read_text(encoding="utf-8"))
FIG = ROOT / "reports/figures"
TAB = ROOT / "reports/tables"

D = R["dataset"]
DQ = R["dirty_data"]
PRE = R["preprocessing"]
DL = R["dl"]
BL = DL["baselines"]
CL = R["clustering_summary"]["metrics"]
PAT = R["patterns"]

with open(TAB / "cluster_profiles.csv", encoding="utf-8") as fh:
    profiles = {int(r["cluster"]): r for r in csv.DictReader(fh)}
with open(TAB / "eval_mixed_clusters.csv", encoding="utf-8") as fh:
    mixed = {int(r["cluster"]): r for r in csv.DictReader(fh)}
with open(TAB / "association_rules.csv", encoding="utf-8") as fh:
    rules_top = next(csv.DictReader(fh))

_TS0 = datetime.fromisoformat(D["first_timestamp_utc"])
_TS1 = datetime.fromisoformat(D["last_timestamp_utc"])
SPAN_DAYS = (_TS1 - _TS0).total_seconds() / 86400
MB = D["file_size_bytes"] / 1024 ** 2
NORMAL_LINES = D["n_lines"] - D["n_alert_lines"]

INK = RGBColor(0x1F, 0x29, 0x33)
MUTED = RGBColor(0x5B, 0x67, 0x70)
BLUE = RGBColor(0x4C, 0x78, 0xA8)
RED = RGBColor(0xE4, 0x57, 0x56)
LIGHT = RGBColor(0xF2, 0xF5, 0xF8)
RULE = RGBColor(0xD9, 0xE2, 0xEC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT = "Calibri"
M = 0.55
W = 12.23
FOOTER = "Data Mining · Kelompok 5 · Progres Final Project"


def idn(v, digits: int = 0) -> str:
    """Indonesian number format: '.' thousands, ',' decimals."""
    return f"{v:,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _box(slide, left, top, width, height):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.02)
    tf.margin_top = tf.margin_bottom = 0
    return tf


def _run(par, text, size, color=INK, bold=False):
    run = par.add_run()
    run.text = text
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return run


def flat(shape):
    """Drop the theme effect reference that renders as a grey drop shadow."""
    style = shape._element.find(qn("p:style"))
    if style is not None:
        shape._element.remove(style)
    shape.shadow.inherit = False
    return shape


def no_borders(cell):
    """Replace the inherited gridline with an explicit nothing, in schema order."""
    tcPr = cell._tc.get_or_add_tcPr()
    for side in ("B", "T", "R", "L"):
        tag = f"ln{side}"
        old = tcPr.find(qn(f"a:{tag}"))
        if old is not None:
            tcPr.remove(old)
        tcPr.insert(0, parse_xml(f'<a:{tag} {nsdecls("a")} w="0"><a:noFill/></a:{tag}>'))


def add_header(slide, kicker: str, title: str):
    tf = _box(slide, M, 0.32, W, 0.3)
    par = tf.paragraphs[0]
    _run(par, kicker.upper(), 10.5, BLUE, True)
    tf = _box(slide, M, 0.6, W, 0.8)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    _run(tf.paragraphs[0], title, 24, INK, True)
    rule = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(M), Inches(1.44), Inches(W), Inches(0.012))
    rule.fill.solid()
    rule.fill.fore_color.rgb = RULE
    rule.line.fill.background()
    flat(rule)


def add_footer(slide, n: int):
    tf = _box(slide, M, 7.06, 9.0, 0.25)
    _run(tf.paragraphs[0], FOOTER, 8.5, MUTED)
    tf = _box(slide, 12.0, 7.06, 0.78, 0.25)
    tf.paragraphs[0].alignment = PP_ALIGN.RIGHT
    _run(tf.paragraphs[0], str(n), 8.5, MUTED)


def bullets(slide, items, left, top, width, height, size: float = 14):
    tf = _box(slide, left, top, width, height)
    for i, item in enumerate(items):
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        par.space_after = Pt(7)
        par.line_spacing = 1.1
        _run(par, "• " + item, size, INK)


def fit_picture(slide, name: str, left, top, width, height):
    path = FIG / f"{name}.png"
    ow, oh = Image.open(path).size
    scale = min(width / ow, height / oh)
    w, h = ow * scale, oh * scale
    slide.shapes.add_picture(
        str(path),
        Inches(left + (width - w) / 2),
        Inches(top + (height - h) / 2),
        Inches(w),
        Inches(h),
    )


def add_table(slide, data, left, top, width, col_widths, row_h=0.33, size: float = 10.5):
    rows, cols = len(data), len(data[0])
    shape = slide.shapes.add_table(rows, cols, Inches(left), Inches(top), Inches(width), Inches(row_h * rows))
    table = shape.table
    tblPr = table._tbl.tblPr
    for style_el in tblPr.findall(qn("a:tableStyleId")):
        tblPr.remove(style_el)
    for j, cw in enumerate(col_widths):
        table.columns[j].width = Inches(cw)
    for i in range(rows):
        table.rows[i].height = Inches(row_h)
    for i, row in enumerate(data):
        for j, value in enumerate(row):
            cell = table.cell(i, j)
            cell.margin_left = cell.margin_right = Inches(0.05)
            cell.margin_top = cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            no_borders(cell)
            cell.fill.solid()
            if i == 0:
                cell.fill.fore_color.rgb = BLUE
            else:
                cell.fill.fore_color.rgb = WHITE if i % 2 else LIGHT
            par = cell.text_frame.paragraphs[0]
            cell.text_frame.word_wrap = True
            _run(par, str(value), size, WHITE if i == 0 else INK, i == 0)
    return table


def notes(slide, speaker: str, text: str):
    slide.notes_slide.notes_text_frame.text = f"Pembicara: {speaker}\n{text}"


def slide_title(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.18), Inches(7.5))
    bar.fill.solid()
    bar.fill.fore_color.rgb = BLUE
    bar.line.fill.background()
    flat(bar)
    tf = _box(slide, 0.9, 0.9, 11.6, 2.2)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    par = tf.paragraphs[0]
    par.line_spacing = 1.1
    _run(par, CFG["title"], 28, INK, True)
    tf = _box(slide, 0.9, 3.2, 11.6, 0.35)
    _run(tf.paragraphs[0], "Laporan Progres Final Project", 16, MUTED)
    tf = _box(slide, 0.9, 3.65, 11.6, 0.3)
    _run(tf.paragraphs[0], f"{CFG['course']} · {CFG['event']} · {CFG['date']}", 13, MUTED)
    rows = [["Nama", "NRP"]] + [[m["name"], m["nrp"]] for m in CFG["team"]]
    add_table(slide, rows, 0.9, 4.3, 11.5, [7.4, 4.1], row_h=0.34, size=11)
    notes(slide, "Nafi", "Perkenalkan tim; sebut bahwa presentasi ini fokus pada progres sampai tahap klasterisasi.")


def slide_team(prs, n):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(slide, "Tim", "Lima orang dengan lima alur kerja yang jelas")
    rows = [["Nama", "NRP", "Tugas utama"]] + [
        [m["name"], m["nrp"], m["focus"]] for m in CFG["team"]
    ]
    add_table(slide, rows, M, 1.62, W, [4.3, 1.9, 6.03], row_h=0.62, size=10.5)
    tf = _box(slide, M, 6.05, W, 0.6)
    _run(tf.paragraphs[0], "Setiap alur kerja punya keluaran yang bisa diperiksa ulang.", 12, INK)
    add_footer(slide, n)
    notes(slide, "Nafi", "Sebut lima alur dan pemiliknya. Tiap alur sudah punya keluaran yang bisa ditunjukkan.")

def slide_background(prs, n):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(slide, "Latar belakang", "Jutaan baris log mentah dan analisis manual yang lambat")
    bullets(slide, [
        f"Blue Gene/L menulis {idn(D['n_lines'])} baris log mentah yang tidak terstruktur.",
        "Isinya campuran aktivitas rutin, peringatan, dan kegagalan perangkat keras atau jaringan.",
        "Analisis manual lambat dan rawan false alarm kalau hanya mengandalkan pencocokan kata kunci.",
        "Operator butuh pengelompokan otomatis supaya jenis gangguan berulang cepat dipetakan.",
        "Tujuan kami mengelompokkan pesan log ke klaster jenis masalah tanpa label sebagai dasar triase insiden otomatis.",
    ], M, 1.62, 6.9, 4.6, size=13.5)
    fit_picture(slide, "eda_alert_ratio", 7.75, 1.75, 5.0, 4.4)
    add_footer(slide, n)
    notes(slide, "Nafi", "Jelaskan skala data dan bahwa label hanya untuk validasi; lanjut ke penelitian sebelumnya.")


def slide_sota(prs, n):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(slide, "State of the art", "Dua penelitian terdekat dan posisi proyek kelompok")
    rows = [
        ["Aspek",
         "Paper 1: Zhu dkk. (IEEE, 2023)",
         "Paper 2: Aziz & Munir (IEEE Access, 2024)",
         "Posisi proyek kelompok"],
        ["Judul / fokus",
         "Loghub: benchmark dataset log sistem untuk analitik log berbasis AI",
         "Anomaly detection in logs using deep learning",
         "Klasterisasi jenis masalah pada log BGL"],
        ["Metode",
         "Taksonomi log parsing dan benchmark analisis log",
         "Pembersihan token variabel lalu WordPiece dan BERT encoder. Autoencoder dan SOM/K-Means dengan silhouette",
         "Drain3 untuk template. Embedding LSTM/GRU lalu K-Means atau HDBSCAN dengan silhouette"],
        ["Data dan hasil",
         "19 dataset sistem termasuk BGL dengan 4,75 juta baris",
         "BGL dan HDFS. Hasil dilaporkan lebih baik dibanding DeepLog dan LogAnomaly",
         f"BGL penuh dengan {idn(D['n_lines'])} baris dan {idn(PRE['n_windows'])} jendela"],
        ["Perbedaan (gap)",
         "Fokus penyediaan dataset dan klasifikasi anomali umum",
         "Klasifikasi biner normal vs anomali dan butuh komputasi berat",
         "Fokus multi-klaster jenis pesan yang ringan dan interpretatif"],
    ]
    table = add_table(slide, rows, M, 1.58, W, [1.55, 3.25, 3.5, 3.93], row_h=0.95, size=9.5)
    table.rows[0].height = Inches(0.5)
    tf = _box(slide, M, 6.1, W, 0.4)
    _run(tf.paragraphs[0], "Keduanya mengklasifikasi anomali. Proyek ini mengelompokkan jenis masalah tanpa memakai label alert.", 10, MUTED)
    add_footer(slide, n)
    notes(slide, "Nazwar", "Satu kalimat per paper. Akhiri dengan celah: keduanya mengklasifikasi anomali sedangkan proyek ini mengelompokkan jenis masalah.")

def slide_dataset(prs, n):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(slide, "Dataset",
               f"BGL dari Loghub: {idn(MB, 2)} MB log mentah dan {idn(D['n_lines'])} baris")
    periode = (f"{_TS0.strftime('%-d %b %Y')} sampai {_TS1.strftime('%-d %b %Y')} "
               f"({idn(SPAN_DAYS, 1)} hari)")
    rows = [
        ["Aspek", "Nilai"],
        ["Sumber", "Loghub (Zenodo), Blue Gene/L, LLNL"],
        ["Periode", periode],
        ["Baris", idn(D["n_lines"])],
        ["Normal", f"{idn(NORMAL_LINES)} ({idn(100 - 100 * D['alert_line_ratio'], 2)}%)"],
        ["Alert", f"{idn(D['n_alert_lines'])} ({idn(100 * D['alert_line_ratio'], 2)}%)"],
        ["Tag alert", idn(D["n_distinct_alert_tags"])],
        ["Node / komponen", f"{idn(D['n_distinct_nodes'])} / {idn(D['n_distinct_components'])}"],
    ]
    add_table(slide, rows, M, 1.62, 6.3, [1.9, 4.4], row_h=0.4, size=10)
    bullets(slide, [
        "Atribut: tag alert, waktu, node, komponen, severity, dan isi pesan.",
        "Jenis data teks semi-terstruktur tanpa skema tetap.",
    ], M, 5.0, 6.3, 1.9, size=11)
    fit_picture(slide, "eda_lines_per_day", 7.1, 1.62, 5.65, 3.1)
    tf = _box(slide, 7.1, 4.8, 5.65, 0.28)
    _run(tf.paragraphs[0], "Volume harian stabil dan alert hanya lapisan tipis.", 9, MUTED)
    bullets(slide, [
        f"Pesan alert tersebar di {idn(D['n_distinct_alert_tags'])} tag sehingga jenis masalahnya beragam.",
        "Alasan memilih BGL: log nyata dari superkomputer, berlabel alert, dan dipakai kedua paper pembanding.",
    ], 7.1, 5.12, 5.65, 1.7, size=11.5)
    add_footer(slide, n)
    notes(slide, "Rayyan", "Sebut sumber, rentang waktu, ukuran data, dan atribut yang dipakai.")

def slide_eda(prs, n):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(slide, "EDA", "Data bersih secara sintaks, tetapi kotor secara semantik")
    fit_picture(slide, "eda_alert_tags", M, 1.62, 5.9, 2.4)
    fit_picture(slide, "eda_level_by_alert", M, 4.15, 5.9, 2.6)
    bullets(slide, [
        (f"FATAL bukan alert: {idn(D['fatal_level_lines'])} baris FATAL, "
         f"{idn(D['fatal_level_not_alert'])} di antaranya normal."),
        (f"{idn(DQ['empty_content'])} pesan kosong dan "
         f"{idn(DQ['node_is_dash_NULL_or_UNKNOWN'])} baris tanpa node yang bisa dipakai."),
        f"{idn(DQ['n_time_gaps_over_1h'])} jeda waktu lebih dari 1 jam.",
        "Alert datang bergelombang, jadi kontrol pembanding harus cocok secara waktu.",
    ], 6.7, 1.7, 6.08, 4.8, size=13)
    add_footer(slide, n)
    notes(slide, "Rayyan", "Jelaskan dua temuan yang mengubah desain: FATAL bukan alert, dan alert bergelombang.")


def slide_prep(prs, n):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(slide, "Pra-pemrosesan",
               f"Dari teks bebas ke {idn(PRE['n_templates'])} template, lalu jendela 20 event")
    tf = _box(slide, M, 1.55, W, 0.3)
    _run(tf.paragraphs[0],
         (f"{idn(PRE['n_unique_messages'])} pesan unik → {idn(PRE['n_templates'])} template; "
          f"kosakata {idn(PRE['vocab_size_incl_pad_unk'])} id"), 12, INK)
    fit_picture(slide, "prep_window_diagram", M, 1.95, 6.0, 2.4)
    rows = [["Split", "Jendela", "Alert", "Token UNK"]]
    for key, label in (("train", "Latih"), ("val", "Validasi"), ("test", "Uji")):
        s = PRE["per_split"][key]
        rows.append([label, idn(s["n_windows"]), idn(100 * s["alert_window_ratio"], 2) + "%",
                     idn(100 * s["unk_ratio"], 2) + "%"])
    rows.append(["Total", idn(PRE["n_windows"]), "-", "-"])
    add_table(slide, rows, 6.8, 1.95, 5.98, [1.8, 1.5, 1.3, 1.38], row_h=0.4, size=10)
    bullets(slide, [
        "Masking mengganti angka, hex, IP, dan nama node sebelum Drain3 mengelompokkan pesan.",
        (f"Token UNK di uji {idn(100 * PRE['per_split']['test']['unk_ratio'], 2)}% karena mesin "
         "menulis pesan baru setelah periode latih."),
    ], M, 4.6, W, 2.0, size=12.5)
    add_footer(slide, n)
    notes(slide, "Rayyan", "Jelaskan masking → template → jendela dengan bahasa sendiri; UNK tinggi itu konsep drift, bukan bug.")


def slide_method(prs, n):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(slide, "Metodologi", "Alur penelitian, model next-event LSTM/GRU, dan tiga jalur evaluasi")
    labels = ["Log BGL", "Parse + template", "Jendela + split",
              "Pola (FP-Growth)", "LSTM/GRU → embedding", "Klaster + evaluasi"]
    xs = [0.55, 2.5, 4.45, 6.4, 8.35, 10.3]
    for x, label in zip(xs, labels):
        box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(1.62),
                                     Inches(1.75), Inches(1.0))
        box.fill.solid()
        box.fill.fore_color.rgb = BLUE
        box.line.fill.background()
        flat(box)
        tf = box.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = Inches(0.04)
        par = tf.paragraphs[0]
        par.alignment = PP_ALIGN.CENTER
        _run(par, label, 10.5, WHITE, True)
    for x in xs[:-1]:
        arrow = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + 1.78), Inches(2.03),
                                       Inches(0.19), Inches(0.18))
        arrow.fill.solid()
        arrow.fill.fore_color.rgb = BLUE
        arrow.line.fill.background()
        flat(arrow)
    rows = [
        ["Model", "Nilai"],
        ["Embedding / hidden", "64 / 128"],
        ["Layer / dropout", "2 / 0,2"],
        ["Parameter LSTM", idn(DL["lstm"]["n_params"])],
        ["Parameter GRU", idn(DL["gru"]["n_params"])],
        ["Perangkat", "RTX 5060 (CUDA 12.8)"],
    ]
    add_table(slide, rows, M, 3.05, 6.9, [2.6, 4.3], row_h=0.36, size=10)
    bullets(slide, [
        "Model memprediksi event berikutnya dari 19 event sebelumnya; embeddingnya dipakai untuk klasterisasi.",
        "Pola dicari dengan aturan asosiasi dan sequential pattern, dibandingkan kontrol yang cocok secara waktu.",
        "Metrik: top-1, silhouette, NMI/ARI tag, lift.",
    ], 7.8, 3.05, 4.95, 3.5, size=12)
    add_footer(slide, n)
    notes(slide, "Nafi", "Telusuri panah alur; sebut bahwa tiap tahap punya output yang disimpan.")


def slide_results_patterns(prs, n):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(slide, "Hasil", "Pola pra-alert kuat secara statistik, tetapi bukan peramal")
    fit_picture(slide, "pat_top_rules_lift", M, 1.62, 6.1, 4.6)
    steps = PAT["checks"]["threshold_steps_rules"][0]
    bullets(slide, [
        f"Penambangan pola: {idn(steps['n_itemsets'])} itemset → {idn(steps['n_rules'])} aturan.",
        (f"Aturan teratas: support {idn(float(rules_top['support']), 4)}, "
         f"confidence {idn(float(rules_top['confidence']), 4)}, "
         f"lift {idn(float(rules_top['lift']), 4)}."),
        "Lift 2,0 adalah batas teoretis karena jumlah kelas seimbang; bukan akurasi sempurna.",
    ], 6.9, 1.7, 5.88, 2.6, size=12)
    rows = [
        ["Model", "top-1 semua", "top-1 UNK-free"],
        ["LSTM", idn(100 * DL["lstm"]["test"]["top1"], 1) + "%",
         idn(100 * DL["lstm"]["test_unk_free"]["top1"], 1) + "%"],
        ["GRU", idn(100 * DL["gru"]["test"]["top1"], 1) + "%",
         idn(100 * DL["gru"]["test_unk_free"]["top1"], 1) + "%"],
        ["Bigram", idn(100 * BL["detail"]["test_all"]["bigram"]["top1"], 1) + "%",
         idn(100 * BL["detail"]["test_unk_free"]["bigram"]["top1"], 1) + "%"],
        ["Repeat-last", idn(100 * BL["detail"]["test_all"]["repeat_last"]["top1"], 1) + "%",
         idn(100 * BL["detail"]["test_unk_free"]["repeat_last"]["top1"], 1) + "%"],
    ]
    add_table(slide, rows, 6.9, 4.35, 5.88, [2.2, 1.84, 1.84], row_h=0.34, size=9.5)
    bullets(slide, ["Bigram menang di semua jendela, LSTM menang di jendela tanpa UNK: urutan tetap dipelajari."],
            6.9, 6.1, 5.88, 0.85, size=11.5)
    add_footer(slide, n)
    notes(slide, "Bima", "Bacakan support/confidence/lift, lalu tabel: bigram baseline kuat, LSTM unggul saat tidak ada UNK.")


def slide_results_clusters(prs, n):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(slide, "Hasil", "Klaster terbentuk rapi, tetapi kecocokan dengan label alert masih rendah")
    names = {"bow": "Bag-of-events", "tfidf_svd": "TF-IDF+SVD", "lstm": "LSTM", "gru": "GRU"}
    rows = [["Representasi", "k", "Silhouette", "NMI tag"]]
    for m in CL:
        if m["algorithm"] != "MiniBatchKMeans":
            continue
        rows.append([names[m["representation"]], idn(m["k"]),
                     idn(m["silhouette"], 3), idn(m["nmi_alert_tag"], 3)])
    add_table(slide, rows, M, 1.62, 6.9, [2.6, 0.8, 1.75, 1.75], row_h=0.4, size=10.5)
    fit_picture(slide, "clu_umap_clusters", 7.75, 1.62, 5.0, 2.5)
    lstm_nmi = next(m["nmi_alert_tag"] for m in CL
                    if m["representation"] == "lstm" and m["algorithm"] == "MiniBatchKMeans")
    bullets(slide, [
        f"LSTM memberi NMI tag tertinggi ({idn(lstm_nmi, 3)}), tetapi nilainya masih kecil.",
        (f"Klaster 34 berisi {idn(int(profiles[34]['size']))} jendela "
         f"({idn(100 * float(profiles[34]['share']), 1)}% uji) dan "
         f"{idn(100 * float(mixed[34]['unk_share']), 1)}% di antaranya UNK."),
        "Ini kendala yang akan kami tangani di tahap evaluasi berikutnya.",
    ], M, 4.6, W, 2.2, size=12.5)
    add_footer(slide, n)
    notes(slide, "Bima", "Jelaskan bahwa NMI rendah artinya klaster menangkap jenis pesan, bukan status alert.")


def slide_plan(prs, n):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(slide, "Rencana", "Yang sudah selesai dan yang menyusul")
    rows = [
        ["Tahap", "Status"],
        ["S00-S02 (setup, data, EDA, pra-pemrosesan)", "selesai"],
        ["S03 (penambangan pola)", "selesai"],
        ["S04-S05 (training LSTM/GRU)", "selesai"],
        ["S06 (klasterisasi)", "selesai"],
        ["S07 (evaluasi dan analisis)", "menyusul"],
        ["S08 (aplikasi demo)", "menyusul"],
        ["S09 (laporan final)", "menyusul"],
    ]
    add_table(slide, rows, M, 1.62, 6.9, [4.8, 2.1], row_h=0.42, size=10.5)
    rows = [["Kapan", "Target"]] + [[t["when"], t["what"]] for t in CFG["timeline"]]
    add_table(slide, rows, 7.75, 1.62, 5.03, [1.9, 3.13], row_h=0.55, size=10.5)
    tf = _box(slide, M, 5.6, W, 0.6)
    _run(tf.paragraphs[0],
         "Setelah presentasi ini: S07 evaluasi, S08 aplikasi demo, lalu S09 laporan final.", 11.5, MUTED)
    add_footer(slide, n)
    notes(slide, "Zaki", "Sebut sisa pekerjaan tanpa menjanjikan tanggal yang belum pasti.")


def slide_refs(prs, n):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(slide, "Referensi", "Dua penelitian pembanding dan sumber dataset")
    rows = [
        ["No", "Sitasi", "Sumber"],
        ["[1]", 'J. Zhu, S. He, P. He, J. Liu, and M. R. Lyu, "Loghub: A large collection of system log datasets for AI-driven log analytics," Proc. IEEE ISSRE, 2023.',
         "IEEE, pp. 355-366"],
        ["[2]", 'A. Aziz and K. Munir, "Anomaly detection in logs using deep learning," IEEE Access, vol. 12, pp. 176124-176135, 2024.',
         "IEEE, doi:10.1109/ACCESS.2024.3506332"],
        ["Asal log", 'A. Oliner and J. Stearley, "What supercomputers say: A study of five system logs," Proc. IEEE/IFIP DSN, 2007.',
         "IEEE/IFIP, pp. 575-584"],
    ]
    table = add_table(slide, rows, M, 1.62, W, [1.0, 8.7, 2.53], row_h=0.78, size=10)
    table.rows[0].height = Inches(0.45)
    tf = _box(slide, M, 5.0, W, 0.7)
    _run(tf.paragraphs[0], "Paper 1 juga menjadi sumber dataset BGL yang dipakai di penelitian ini.", 11, MUTED)
    add_footer(slide, n)
    notes(slide, "Nazwar", "Cukup sebut dua jurnal pembanding dan asal dataset.")

def main():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    slide_title(prs)
    slide_team(prs, 2)
    slide_background(prs, 3)
    slide_sota(prs, 4)
    slide_dataset(prs, 5)
    slide_eda(prs, 6)
    slide_prep(prs, 7)
    slide_method(prs, 8)
    slide_results_patterns(prs, 9)
    slide_results_clusters(prs, 10)
    slide_plan(prs, 11)
    slide_refs(prs, 12)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT))
    print(f"slides: {len(prs.slides._sldIdLst)}")
    print(OUT.relative_to(ROOT))
    print(f"size: {OUT.stat().st_size} bytes")


if __name__ == "__main__":
    main()
