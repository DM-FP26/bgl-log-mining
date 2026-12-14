# E7 - Delivery and scenario annex

Status: **selesai**, termasuk lampiran skenario A/B/C.
Tanggal: 2026-12-14
Branch: `eda-driven`

## Apa yang dikerjakan

- `reports/results.json` (skema v3) dirakit oleh `scripts/e7_results.py`
  dari tabel tahap; semua angka di laporan dan catatan berasal dari sana.
- Laporan dwibahasa: `docs/report.md` (id) dan `docs/en/report.md` (en).
- Tes skema menjaga disiplin: hasil negatif tercatat negatif, test dibaca
  satu kali, lampiran berlabel eksploratif.
- Lampiran E2: tiga skenario pra-registrasi dijalankan setelah pembekuan.

## Hasil lampiran (eksploratif, hanya validasi, test tidak dibaca)

| skenario | pertanyaan | hasil |
|---|---|---|
| A jendela 20/30/60 | apakah peringkat baseline berubah | tidak; bigram > repeat-last > majority di semua ukuran; baris 30 mereproduksi angka terkunci persis |
| B node badai | apakah clustering ditopang satu badai | di validasi tidak: node badai mendominasi 0 jendela validasi (alert-nya semua di train); menghapusnya dari fit justru menaikkan NMI sedikit |
| C masker mati | apakah masking menolong atau menyembunyikan sinyal | menolong: pesan persis membuat kosakata 921 → 65.319, UNK validasi 19,44% → 70,55%, bigram 0,8877 → 0,8359, NMI biner 0,0845 → 0,0000 |

Lampiran tidak mengubah konfigurasi yang dilaporkan, sesuai kunci E2.
Dominasi badai di test tetap berstatus batasan yang dinyatakan, bukan
sebab yang terbukti; membuktikannya butuh membaca test lagi, dan itu tidak
dilakukan.

## Bukti

- `reports/tables/e7_annex_a_windows.csv`, `e7_annex_b_nodes.csv`,
  `e7_annex_c_masks.csv`, `e7_annex_summary.json`
- `reports/results.json` → `exploratory_annex`
- `reports/tables/e5_test_lock.json` (test satu kali, tidak berubah)
- `scripts/e7_annex_scenarios.py` (pemindaian ulang memverifikasi
  kesetaraan dengan `windows_X` terkunci sebelum skenario apa pun berjalan)
