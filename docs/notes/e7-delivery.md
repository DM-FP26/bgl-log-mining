# E7 - Delivery, results, dan lampiran skenario

Status: **selesai**, termasuk lampiran A/B/C/D/E.
Tanggal: 2026-12-15
Branch: `eda-driven`

## Tujuan

Menyatukan semua angka tahap ke `reports/results.json` (skema v3) sebagai
sumber tunggal, menyusun laporan dwibahasa, dan menjalankan lampiran
eksploratif tanpa mengubah keputusan beku. Keluaran utama project adalah
jawaban pertanyaan clustering (E5), diagnostik drift (Lampiran D), dan dua
peta klaster bernama (Lampiran E).

## Yang dikerjakan

- `reports/results.json` (skema v3) dirakit oleh `scripts/e7_results.py` dari
  tabel tahap; semua angka laporan berasal dari sana.
- Laporan dwibahasa: [`docs/report.md`](../report.md) (id) dan
  [`docs/en/report.md`](../en/report.md) (en).
- Kartu bukti skenario: [`docs/scenarios.md`](../scenarios.md) dan
  [`docs/en/scenarios.md`](../en/scenarios.md).
- Penamaan klaster: [`docs/cluster-names.md`](../cluster-names.md) dan
  [`docs/en/cluster-names.md`](../en/cluster-names.md).
- Lampiran E2 (A/B/C) dan memo D/E dijalankan setelah pembekuan; test resmi
  tidak dibaca ulang oleh D/E.

## Hasil lampiran (eksploratif)

| ID | pertanyaan | hasil | bukti |
|---|---|---|---|
| A / S3 | ukuran jendela 20/30/60 mengubah peringkat? | tidak; bigram 0.8877 di semua ukuran, baris 30 mereproduksi angka terkunci | `e7_annex_a_windows.csv`, `e7_annex_summary.json` |
| B / S2 | clustering ditopang node badai? | di validasi tidak; node badai mendominasi 0 jendela validasi; hapus/batas menaikkan NMI sedikit | `e7_annex_b_nodes.csv`, `e7_annex_summary.json` |
| C / S1 | masking menolong? | menolong; kosakata 921 → 65.319, UNK validasi 19,44% → 70,55%, bigram 0.8877 → 0.8359, NMI biner 0.0845 → 0.0000 | `e7_annex_c_masks.csv`, `e7_annex_summary.json` |
| D / S4 | drift penyebab negatif? | terbukti; UNK D_test 0,21% vs 68,45%, NMI tag GRU 0.7521 (k=20) / 0.7322 (k=15) vs 0.0731 | `e7_annex_d_summary.json`, `e7_annex_d_*.csv`, memo 2026-12-14 |
| E | nama klaster post-hoc | lapisan interpretasi; nama dibantu LLM, diaudit manusia; tanpa refit; peta resmi vs D terpisah | `e_annex_*.csv`, `e_annex_e_summary.json`, memo 2026-12-15 |

Lampiran tidak mengubah konfigurasi yang dilaporkan, sesuai kunci E2.
Dominasi badai di test tetap berstatus batasan yang dinyatakan, bukan sebab
yang terbukti.

## Bukti

- `reports/results.json` → semua key tahap + `exploratory_annex`
- `reports/tables/e7_annex_summary.json`, `e7_annex_d_summary.json`,
  `e7_annex_a_windows.csv`, `e7_annex_b_nodes.csv`, `e7_annex_c_masks.csv`,
  `e7_annex_d_*.csv`, `e_annex_*.csv`, `e_annex_e_summary.json`
- `reports/tables/e5_test_lock.json` (test satu kali, tidak berubah)
- `scripts/e7_annex_scenarios.py`, `scripts/e7_annex_d_random_split.py`,
  `scripts/e7_annex_e_cluster_naming.py`, `scripts/e7_results.py`
- [`docs/scenarios.md`](../scenarios.md), [`docs/cluster-names.md`](../cluster-names.md)
