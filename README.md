# Clustering Log Superkomputer BGL

**Pertanyaan utama project ini: dapatkah jendela log superkomputer BGL
dikelompokkan menjadi kelompok yang bermakna?** Rebuild ini menjawabnya
dengan rantai keputusan yang bisa diaudit: setiap parameter punya artefak EDA
di belakangnya, ambang `k`/metrik ditulis sebelum eksperimen, dan test dinilai
tepat satu kali.

Bahasa: **id** | [English](docs/en/README.md)

```mermaid
flowchart TD
  Q["Pertanyaan utama<br/>Dapatkah jendela log BGL dikelompokkan<br/>menjadi kelompok yang bermakna?"] --> RAW["Log mentah BGL<br/>4,747,963 baris · 348,460 alert"]
  RAW --> MASK["Masking<br/>IP → ADDRESS · node → NODE · teks → template"]
  MASK --> VOC["Kosakata template<br/>920 template + 1 UNK = 921 ID"]
  MASK --> EDA["E1 · EDA, 10 analisis<br/>hening 96,54% · satu node 43,7% alert<br/>3.967 template baru setelah hari ke-30"]

  VOC --> WIN["Jendela tetap<br/>30 event · langkah 30 · 158.263 jendela"]
  WIN --> SPLIT["Split kronologis 70/15/15<br/>train 110.693 · validasi 24.083 · test 23.487 jendela"]

  SPLIT --> REP["E4 · representasi untuk clustering<br/>TF-IDF+SVD(64) vs embedding GRU<br/>pendukung next-event: bigram 0.8877 terkuat · GRU 0.8961<br/>(+0,84 poin vs ambang +2,0 → gagal kriteria prediksi)"]
  REP --> CLUS["E5 · clustering (inti)<br/>pilih k 2..20 dan representasi di validasi<br/>GRU k=15 · sil 0.7562 &gt; TF-IDF+SVD k=17 · sil 0.6413"]
  CLUS -->|"test sekali, terkunci"| TEST["Test resmi: apakah klaster bermakna?<br/>internal: sil 0.8685 · DB 1.019 · CH 9.993<br/>eksternal: NMI biner 0.0337 · NMI tag 0.0731<br/>ambang 0,05 / 0,10 → tidak selaras label<br/>6/15 klaster kosong · drift blob 68,6% jendela, 97,7% UNK"]

  SPLIT -.->|"S4: acak jendela train+validasi"| D["Lampiran D · diagnostik drift<br/>UNK D_test 0,21% vs 68,45%<br/>NMI tag 0.0731 → 0.7521 (k=20) / 0.7322 (k=15)<br/>0/15 klaster kosong → struktur pulih saat kosakata sama"]
  TEST --> ANS["Jawaban<br/>Secara geometri klaster terbentuk;<br/>secara semantik gagal di test kronologis karena drift.<br/>Saat drift dihilangkan (Lampiran D), struktur pulih."]
  D --> ANS

  EDA -.->|"S1: tanpa mask"| C["Lampiran C · masks off<br/>UNK validasi 70,55% vs 19,44% · bigram 0.8359 vs 0.8877"]
  EDA -.->|"S2: hapus node badai"| B["Lampiran B · node ablation<br/>NMI biner val 0.0759 → 0.0814<br/>badai bukan penopang di validasi"]
  EDA -.->|"S3: ukuran jendela lain"| A["Lampiran A · jendela 20/30/60<br/>peringkat stabil · bigram 0.8877"]

  ANS --> MAPS["Lampiran E · dua peta klaster bernama<br/>post-hoc: nama dibantu LLM, diaudit manusia<br/>bukan ground truth, tanpa refit, ID tidak sebanding"]
  TEST --> MAPS
  D --> MAPS
  MAPS --> OUT["Keluaran utama<br/>results.json v3 + dua tabel peta klaster<br/>e_annex_official_cluster_names.csv<br/>e_annex_scenarioD_cluster_names.csv"]
```

Kotak putus-putus = pengecekan eksploratif; tidak ada yang mengubah
konfigurasi yang dilaporkan.

## Jawaban singkat

- **Secara geometri klaster terbentuk.** Test resmi: silhouette 0.8685,
  Davies-Bouldin 1.019, Calinski-Harabasz 9.993.
- **Secara semantik tidak selaras label.** Test: NMI biner **0.0337**, NMI 41
  tag **0.0731** melawan ambang pra-registrasi 0,05 / 0,10. Cek label acak:
  NMI 0.0002. Test dievaluasi **1 kali** (2026-12-13), dikunci di
  `reports/tables/e5_test_lock.json`.
- **Bentuk cluster bermasalah.** 6 dari 15 klaster kosong di test; satu
  cluster dominan menampung 68,6% jendela test, 95,1% alert test, dan 97,7%
  UNK.
- **Penyebabnya drift kosakata, bukan implementasi.** 68,45% event test
  memakai template yang tidak ada di train. Lampiran D (split acak atas
  jendela train+validasi resmi, test tidak dibaca ulang) menjatuhkan UNK
  D_test ke 0,21% dan menaikkan NMI tag GRU dari 0.0731 ke 0.7521 pada k=20
  (0.7322 pada k=15 sebanding), dengan 0/15 klaster kosong. Saat kosakata
  sama, struktur yang bermakna muncul.
- **Dua peta klaster bernama** (post-hoc, eksploratif): peta resmi k=15
  (`The Drift Blob`, 6 `Ghost Neighborhood`) dan peta skenario D k=15
  (`DTLB Alert Storm` 92,3% jendela alert, `Storage Alert Cluster` 95,8%).
- **E4 adalah representasi/pembanding pendukung, bukan tujuan.** Untuk
  prediksi event berikutnya, bigram 0.8877 terkuat; GRU 0.8961, +0,84 poin
  vs ambang +2,0 → gagal kriteria itu. Embedding GRU tetap dipakai sebagai
  kandidat representasi clustering dan terpilih di validasi (k=15, sil 0.7562
  vs TF-IDF+SVD k=17, sil 0.6413).

**Catatan penamaan klaster.** Nama di Lampiran E adalah lapisan interpretasi
post-hoc: draf nama mekanis, nama **dibantu LLM dan diaudit manusia** sebelum
commit. Itu **bukan ground-truth label**, tidak pernah dipakai untuk training,
pemilihan, atau evaluasi, dan tidak ada refit atau re-clustering. Peta resmi
dan peta skenario D dipisah karena ID k-means tidak sebanding antar run.
Detail: [`docs/cluster-names.md`](docs/cluster-names.md).

## Mulai dari mana

| Pertanyaan | Buka |
|---|---|
| Peta seluruh dokumen dan aturan otoritas | [`docs/MAP.md`](docs/MAP.md) |
| Laporan naratif lengkap (id / en) | [`docs/report.md`](docs/report.md) / [`docs/en/report.md`](docs/en/report.md) |
| Pipeline dari titik masuk: E0-E7, perintah, artefak | [`docs/pipeline.md`](docs/pipeline.md) |
| Dua peta klaster dan provenansi penamaan | [`docs/cluster-names.md`](docs/cluster-names.md) |
| Bukti tiap skenario eksploratif (S1-S4, Lampiran A-E) | [`docs/scenarios.md`](docs/scenarios.md) |
| Dashboard presentasi Streamlit (4 tab) | [`app/main.py`](app/main.py) + panduan di [`docs/pipeline.md`](docs/pipeline.md#aplikasi-presentasi-streamlit) |
| Sumber tunggal angka | [`reports/results.json`](reports/results.json) |
| Log keputusan dan pra-registrasi | [`docs/decisions/DECISION-LOG.md`](docs/decisions/DECISION-LOG.md) |

## Menjalankan aplikasi secara lokal

Kalau kamu baru clone atau pull repo ini dan mau membuka dashboard Streamlit-nya:

```bash
# 1. clone repo lalu masuk ke foldernya
git clone https://github.com/DM-FP26/bgl-log-mining.git
cd bgl-log-mining

# 2. aplikasi ada di branch eda-driven (bukan main)
git checkout eda-driven
# sudah punya clone lama? git fetch origin && git checkout eda-driven && git pull

# 3. siapkan venv dan pasang dependensi aplikasi
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install streamlit plotly pandas

# 4. jalankan dari root repo
streamlit run app/main.py
```

Browser terbuka di `http://localhost:8501`. Angka dan tabel sudah ikut di repo
(`reports/results.json`, `reports/tables/`, `reports/figures/`), jadi tidak
perlu menjalankan pipeline E0-E7 atau mengunduh dataset BGL. `pip install -r
requirements.txt` juga bisa, tapi ikut memasang torch untuk pipeline dan tidak
perlu untuk sekadar membuka aplikasi.

## Keluaran

- [**`reports/results.json`**](reports/results.json): sumber tunggal angka
  (skema v3, termasuk blok `exploratory_annex`).
- **Dua peta klaster bernama** (CSV):
  `reports/tables/e_annex_official_cluster_names.csv` dan
  `reports/tables/e_annex_scenarioD_cluster_names.csv`, dijelaskan di
  [`docs/cluster-names.md`](docs/cluster-names.md). Interpretasi post-hoc,
  bukan ground truth.
- **Tabel skenario eksploratif**: `reports/tables/e7_annex_*.csv` dan
  `reports/tables/e7_annex_d_*.csv`, dikartukan di
  [`docs/scenarios.md`](docs/scenarios.md).
- **Laporan dwibahasa**: [`docs/report.md`](docs/report.md) dan
  [`docs/en/report.md`](docs/en/report.md).
- **Catatan bukti per tahap**: [`docs/notes/`](docs/notes/).
- **Aplikasi presentasi Streamlit**: [`app/`](app/) membaca `reports/results.json`
  beserta tabel dan figur; empat tab (Overview, Clusters, Live Parser, Checks),
  istilah penting tertaut ke baris sumber di GitHub. Cara menjalankan ada di
  [`docs/pipeline.md`](docs/pipeline.md#aplikasi-presentasi-streamlit).

## Batasan

- 68,45% event test memakai template yang tidak ada di train; laporan
  menampilkan tampilan UNK-free sebagai petunjuk (biner NMI 0.1313 pada 6.306
  jendela; tag NMI 0.7563 pada 239 jendela, terlalu kecil untuk klaim utama).
- Satu node menyumbang 43,7% alert; lalu lintas alert tidak independen.
- Pemilihan k tidak memberi sanksi klaster kosong; 6 dari 15 kosong di test.
- Silhouette tidak sebanding langsung antar-ruang fitur.
- Skenario D memakai split acak pra-test, bukan estimasi performa produksi.
- Pattern mining dilewati sebelum test disentuh (gerbang viabilitas E1);
  pertanyaan rantai preskursor tidak dijawab.

Status: pipeline E0-E7, lampiran, laporan, tes, dan aplikasi presentasi
Streamlit ([`app/`](app/)) selesai. **Belum dibangun:** notebook terpadu (baru
ada tur E1 di [`notebooks/e1_eda_tour.ipynb`](notebooks/e1_eda_tour.ipynb)).
Panduan menjalankan ulang dan aplikasi ada di [`docs/pipeline.md`](docs/pipeline.md).

## Tim dan kredit

Muhamad Nafi' Mulyo, Bima Satriawan, Ahmad Zaki Fauzan Nabil,
Muhammad Nazwar Fakhrurrozy, Rayyan Binar Ramadhan.
Kelompok 1, Pembelajaran Mesin.

Dataset: log BlueGene/Supercloud, Lawrence Livermore National Labs, via
[Loghub](https://github.com/logpai/loghub) (proyek:
[USENIX CFDR](https://www.usenix.org/cfdr-data#hpc4)). Sitasi: Oliner &
Stearley, *What Supercomputers Say* (DSN 2007); Zhu et al., *Loghub*
(ISSRE 2023, [arXiv:2008.06448](https://arxiv.org/abs/2008.06448)).
