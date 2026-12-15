# Klasifikasi Alert Superkomputer dari Log Sistem (BGL)

Memprediksi alert dari 4,7 juta baris log BlueGene/L (LLNL). Fokus rebuild ini
bukan satu skor tinggi, melainkan **rantai keputusan yang bisa diaudit**:
setiap parameter punya artefak EDA di belakangnya, ambang keberhasilan ditulis
sebelum eksperimen jalan, dan test dinilai tepat satu kali. Hasilnya tiga
*negative results* jujur, dan itu produk utamanya.

Bahasa: **id** | [English](docs/en/README.md)

```mermaid
flowchart TD
  RAW["Log mentah BGL<br/>4,747,963 baris · 348,460 alert"] --> MASK["Masking<br/>IP → ADDRESS · node → NODE · teks → template"]
  MASK --> VOC["Kosakata template<br/>920 template + 1 UNK = 921 ID"]
  MASK --> EDA["E1 · EDA, 10 analisis<br/>3 temuan yang menggerakkan keputusan:<br/>hening 96,54% · satu node 43,7% alert<br/>3.967 template baru setelah hari ke-30"]

  VOC --> WIN["Jendela tetap<br/>30 event · langkah 30<br/>158.263 jendela"]
  WIN --> SPLIT["Split kronologis 70/15/15<br/>train 110.693 · validasi 24.083 · test 23.487 jendela"]

  SPLIT --> PRED["E4 · top-1 event berikutnya (validasi)<br/>GRU 0.8961 · bigram 0.8877<br/>repeat-last 0.8680 · majority 0.0000<br/>GRU +0,84 poin vs ambang +2,0 → gagal"]
  PRED -->|"embedding GRU"| CLUS["E5 · clustering<br/>GRU k=15 · sil 0.7562<br/>TF-IDF+SVD k=17 · sil 0.6413<br/>k dipilih di validasi"]
  CLUS -->|"test sekali, terkunci"| TEST["Test resmi (23.487 jendela)<br/>NMI biner 0.0337 · NMI tag 0.0731<br/>ambang 0,05 / 0,10 → gagal<br/>6/15 klaster kosong · 97,7% UNK di drift blob"]

  EDA -.->|"S1: tanpa mask"| C["Lampiran C · masks off<br/>UNK validasi 70,55% vs 19,44%<br/>bigram 0.8359 vs 0.8877"]
  EDA -.->|"S2: hapus node badai"| B["Lampiran B · node ablation<br/>NMI biner val 0.0759 → 0.0814<br/>badai bukan penopang di validasi"]
  EDA -.->|"S3: ukuran jendela lain"| A["Lampiran A · jendela 20/30/60<br/>peringkat stabil · bigram 0.8877"]
  SPLIT -.->|"S4: acak jendela"| D["Lampiran D · split acak<br/>UNK test 0,21% · NMI tag 0.7521 (k=20)<br/>0/15 klaster kosong"]

  TEST --> NAMEO["Lampiran E · nama klaster resmi<br/>nama dibantu LLM, diaudit manusia<br/>post-hoc, bukan ground truth, tanpa refit"]
  D --> NAMED["Lampiran E · nama klaster skenario D<br/>nama dibantu LLM, diaudit manusia<br/>post-hoc, bukan ground truth, tanpa refit"]

  NAMEO --> RES["E7 · reports/results.json v3<br/>sumber tunggal angka"]
  NAMED --> RES
  TEST --> RES
```

Kotak putus-putus = skenario eksploratif; tidak satu pun mengubah konfigurasi
yang dilaporkan.

## Hasil singkat

- Model terkuat di validasi: **bigram, top-1 0.8877**, baseline murah menang.
- GRU vs bigram: **+0,84 poin** melawan ambang pra-registrasi **+2,0** → gagal.
- Klaster vs label (test): NMI biner **0.0337**, NMI 41 tag **0.0731** melawan
  ambang 0,05 / 0,10 → gagal. Test dievaluasi **1 kali** dan dikunci di
  `reports/tables/e5_test_lock.json`.
- Pattern mining dilewati sebelum test disentuh.
- Penjelasan negatifnya nyata: **drift kosakata**. Lampiran D (split acak,
  hanya pada jendela train+validasi resmi) menjatuhkan UNK test dari 68,45%
  ke 0,21% dan menaikkan NMI tag GRU dari 0.0731 ke 0.7521 pada k=20
  (0.7322 pada k=15 yang sebanding). Representasinya tidak rusak, masa
  depannya yang rusak.
- **Dua peta klaster bernama** (post-hoc, eksploratif): peta resmi k=15
  (`The Drift Blob`, 6 `Ghost Neighborhood`) dan peta skenario D k=15
  (`DTLB Alert Storm` 92,3% jendela alert, `Storage Alert Cluster` 95,8%).
  Bukti: `reports/tables/e_annex_official_cluster_names.csv`,
  `reports/tables/e_annex_scenarioD_cluster_names.csv`; detail:
  [`docs/cluster-names.md`](docs/cluster-names.md).

**Catatan penamaan klaster.** Nama-nama di Lampiran E adalah lapisan
interpretasi post-hoc: draf nama mekanis, nama **dibantu LLM dan diaudit
manusia** sebelum commit. Itu **bukan ground-truth label**, tidak pernah
dipakai untuk training, pemilihan, atau evaluasi, dan tidak ada refit atau
re-clustering. Peta resmi dan peta skenario D terpisah karena ID k-means tidak
sebanding antar run. Detail: [`docs/cluster-names.md`](docs/cluster-names.md).

## Mulai dari mana

| Pertanyaan | Buka |
|---|---|
| Peta seluruh dokumen dan aturan otoritas | [`docs/MAP.md`](docs/MAP.md) |
| Pipeline dari titik masuk: E0 sampai E7, perintah, artefak | [`docs/pipeline.md`](docs/pipeline.md) |
| Laporan naratif lengkap (id / en) | [`docs/report.md`](docs/report.md) / [`docs/en/report.md`](docs/en/report.md) |
| Bukti tiap skenario eksploratif (S1-S4, Lampiran A-E) | [`docs/scenarios.md`](docs/scenarios.md) |
| Penamaan klaster dan provenansinya | [`docs/cluster-names.md`](docs/cluster-names.md) |
| Sumber tunggal angka | [`reports/results.json`](reports/results.json) |
| Log keputusan dan pra-registrasi | [`docs/decisions/DECISION-LOG.md`](docs/decisions/DECISION-LOG.md) |

## Keluaran

- [**`reports/results.json`**](reports/results.json): sumber tunggal angka
  (skema v3, termasuk blok `exploratory_annex`).
- **Dua peta klaster bernama** (CSV): `reports/tables/e_annex_official_cluster_names.csv`
  dan `reports/tables/e_annex_scenarioD_cluster_names.csv`, dijelaskan di
  [`docs/cluster-names.md`](docs/cluster-names.md). Ini interpretasi post-hoc,
  bukan ground truth.
- **Tabel skenario eksploratif**: `reports/tables/e7_annex_*.csv` dan
  `reports/tables/e7_annex_d_*.csv`, dikartukan di
  [`docs/scenarios.md`](docs/scenarios.md).
- **Laporan dwibahasa**: [`docs/report.md`](docs/report.md) dan
  [`docs/en/report.md`](docs/en/report.md).
- **Catatan bukti per tahap**: [`docs/notes/`](docs/notes/).

Status: pipeline E0-E7, lampiran, laporan, dan tes selesai. **Belum dibangun:**
situs web dan notebook terpadu. Panduan menjalankan ulang ada di
[`docs/pipeline.md`](docs/pipeline.md).

## Tim dan kredit

Muhamad Nafi' Mulyo, Bima Satriawan, Ahmad Zaki Fauzan Nabil,
Muhammad Nazwar Fakhrurrozy, Rayyan Binar Ramadhan.
Kelompok 1, Pembelajaran Mesin.

Dataset: log BlueGene/Supercloud, Lawrence Livermore National Labs, via
[Loghub](https://github.com/logpai/loghub) (proyek:
[USENIX CFDR](https://www.usenix.org/cfdr-data#hpc4)). Sitasi: Oliner &
Stearley, *What Supercomputers Say* (DSN 2007); Zhu et al., *Loghub*
(ISSRE 2023, [arXiv:2008.06448](https://arxiv.org/abs/2008.06448)).
