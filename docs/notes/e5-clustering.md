# E5 - Clustering

Status: selesai. Hasil: **negatif** terhadap pra-registrasi eksternal.
Tanggal: 2026-12-13
Branch: `eda-driven`

## Tujuan

**Pertanyaan inti project:** dapatkah jendela 30-event dikelompokkan menjadi
kelompok yang bermakna? Mengelompokkan memakai representasi yang dipilih di
validasi, lalu menilai apakah kelompok itu bermakna terhadap label, sekali
saja di test.

## Metode (sesuai baris 11-14 tabel keputusan)

- Representasi kandidat: TF-IDF + SVD(64) dari train (dibuat E4) dan embedding
  GRU dari checkpoint E4.
- Scaler dan KMeans di-fit pada sampel acak train 200.000 window (seed 42).
  Sampel, bukan seluruh train, karena keterbatasan memori; dicatat.
- k dipilih 2..20 lewat silhouette validasi, seri memilih k lebih kecil.
- Representasi dipilih lewat silhouette validasi juga.
- Test dihitung sekali. Kunci: `reports/tables/e5_test_lock.json`
  (2026-12-13T21:27:52).

## Pemilihan

| representasi | k | silhouette validasi | cluster terisi di validasi |
|---|---|---|---|
| TF-IDF + SVD(64) | 17 | 0.6413 | 7 |
| **embedding GRU** | **15** | **0.7562** | 9 |

Terpilih: **embedding GRU, k=15**.

Karena silhouette tidak sepenuhnya sebanding antar-ruang fitur, ada uji
sensitivitas validasi (test tidak disentuh):

| representasi | silhouette | NMI biner | NMI tag | tag n |
|---|---|---|---|---|
| TF-IDF + SVD(64) | 0.4437 | 0.0845 | 0.2306 | 1.706 |
| embedding GRU | 0.7562 | 0.0759 | 0.4826 | 1.706 |

GRU menang di silhouette dan NMI tag; SVD sedikit menang di NMI biner.
Pilihan silhouette tetap dipakai karena itu yang dipra-registrasi.

## Hasil test (sekali)

Internal:

| metrik | nilai |
|---|---|
| silhouette | 0.8685 |
| Davies-Bouldin | 1.019 |
| Calinski-Harabasz | 9.993,1 |

Eksternal:

| label | NMI | ARI | homogeneity | completeness | purity | n |
|---|---|---|---|---|---|---|
| biner alert | 0.0337 | -0.0732 | 0.0775 | 0.0215 | 0.9106 | 23.487 |
| 41 tag | 0.0731 | 0.0181 | 0.0459 | 0.1807 | 0.6052 | 2.100 |

Ambang pra-registrasi: NMI biner minimal 0,05 dan NMI tag minimal 0,10.
Hasil: **0,0337** dan **0,0731**. Keduanya gagal. Clustering **tidak** memberi
struktur semantik yang cukup.

Pemeriksaan label acak: NMI 0,0002, jadi angka test bukan artefak.

Tampilan tanpa UNK:

| label | NMI | ARI | n |
|---|---|---|---|
| biner | 0.1313 | 0.0568 | 6.306 |
| tag | 0.7563 | 0.9096 | 239 |

Angka tag pada 239 window terlalu kecil untuk diklaim; dilaporkan sebagai
petunjuk, bukan hasil.

## Jarak validasi ke test

NMI tag turun dari 0,4826 (validasi) ke 0,0731 (test). Penyebabnya sama dengan
E1.7: test punya 68,45% UNK dan badai baru yang tidak ada di train. Clustering
yang dilatih di Juni-September tidak mengenali rezim November-Januari.

## Cakupan dan profil

- Satu cluster menampung 16.107 window (68,6% test) dan **95,1% seluruh alert
  test**; 97,7% isinya UNK. Itu badai, bukan "jenis window".
- 6 dari 15 cluster kosong di test. k=15 dipilih silhouette tanpa syarat
  cluster terisi, jadi angka k efektif lebih kecil.
- Cluster non-kosong lain: penghitung jinak (`iar`, `CE sym`, instruction cache),
  `APPSEV`/`KERNMC`, dan `ciod`/socket errors.
- Penamaan cluster dilakukan belakangan sebagai lapisan interpretasi
  post-hoc di Lampiran E (draf mekanis, nama dibantu LLM, diaudit manusia;
  tanpa refit, tanpa re-clustering, test resmi tidak dibaca ulang). Nama
  tersebut bukan ground truth dan tidak dipakai evaluasi; lihat
  [`docs/cluster-names.md`](../cluster-names.md). Profil ada lebih dulu.

## Batasan yang harus ditulis di laporan

- Silhouette tidak sebanding langsung antar-ruang fitur; pilihan representasi
  bergantung pada konvensi ini.
- Pemilihan k tidak memberi sanksi pada cluster kosong. Perbaikan setelah
  melihat test akan melanggar aturan test-sekali, jadi tidak dilakukan.
- Distribusi sangat tidak seimbang: satu cluster menyerap hampir semua alert.
- 68,45% event test adalah UNK.

## Keluaran

- `reports/tables/e5_selection.csv`, `e5_validation_sensitivity.csv`
- `e5_metrics.json`, `e5_coverage.csv`, `e5_cluster_profiles.csv`
- `e5_test_lock.json`

## Langkah berikutnya

E7: laporan dan `results.json` sebagai sumber tunggal angka, termasuk tiga
hasil negatif (GRU tidak lolos, clustering tidak lolos, pattern mining
dilewati).
