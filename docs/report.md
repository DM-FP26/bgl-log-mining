# Laporan - BGL log mining (rebuild EDA-driven)

Sumber tunggal angka: [`reports/results.json`](../reports/results.json),
dibangun oleh `scripts/e7_results.py` dari tabel tahap. Catatan per tahap:
`docs/notes/`. Keputusan: [`docs/decisions/DECISION-LOG.md`](decisions/DECISION-LOG.md).

## Ringkasan

Pipeline selesai: log mentah → event → jendela tetap → representasi → klaster →
evaluasi jujur. EDA benar-benar menggerakkan parameter; hasilnya bukan angka
bagus, tapi tiga hasil negatif yang terdokumentasi.

| hal | nilai |
|---|---|
| dataset | BGL (Loghub), 4.747.963 baris, 348.460 alert (7,34%), 215 hari |
| cocok angka publikasi | ya, selisih 0,0000% |
| jendela | 158.263 jendela @ 30 event, 8,81% positif |
| model terkuat di validasi | bigram, top-1 0,8877 |
| GRU vs bigram | +0,84 poin (ambang +2,0) → **gagal** |
| klaster vs label (test) | NMI biner 0,034; NMI tag 0,073 (ambang 0,05 / 0,10) → **gagal** |
| pattern mining | **dilewati** sebelum test disentuh |
| test dievaluasi | 1 kali (2026-12-13T21:27:52) |

## Apa yang datanya katakan

| temuan | angka | akibat di desain |
|---|---|---|
| waktu hening | 96,5% jam berada di celah > 60 s; median antar-baris 0,026 s | jendela berbasis event, bukan waktu |
| dominasi sumber | satu node 43,7% alert; badai terbesar 152.183 alert | klaster/pola akan didominasi satu sumber |
| dominasi waktu | Juni 2005 = 224.979 alert | split kronologis, metrik per periode |
| label vs severity | semua alert `FATAL`/`FAILURE`, tapi hanya 40,7% baris `FATAL` yang alert | severity jadi baseline, bukan label |
| drift kosakata | 3.967 dari 4.372 template baru setelah hari ke-30; UNK test 68,45% | split kronologis + laporan tampilan tanpa UNK |
| pra-alert sirkular | 99,72% alert punya alert lain dalam 60 s; rata-rata 658 | E6 tidak layak |

## E4 - baseline dan model urutan

Validasi, top-1 prediksi event berikutnya:

| model | semua | tanpa UNK | posisi berubah |
|---|---|---|---|
| majority_next | 0,0000 | 0,0000 | 0,0000 |
| repeat_last | 0,8680 | 0,8432 | 0,0000 |
| bigram | 0,8877 | 0,8650 | 0,2644 |
| GRU (epoch 7/15) | 0,8961 | 0,8762 | 0,3678 |
| selisih GRU - bigram | +0,0084 | +0,0112 | +0,1034 |

Ambang pra-registrasi +0,02 pada semua posisi tidak tercapai. Kenaikan 10,3
poin pada posisi berubah nyata, tapi bukan kriteria yang didaftarkan, jadi
dilaporkan sebagai temuan sekunder.

Run GRU diverifikasi: `best.pt` dimuat ulang di lingkungan kami dan
menghasilkan angka yang sama persis pada data validasi kami.

## E5 - clustering

Pemilihan di validasi: embedding GRU, k=15 (silhouette 0,7562 vs TF-IDF+SVD
0,6413 pada k=17). Uji sensitivitas validasi mengonfirmasi pilihan yang sama
lewat NMI tag (0,4826 vs 0,2306).

Test, sekali:

| aspek | nilai |
|---|---|
| silhouette / Davies-Bouldin / Calinski-Harabasz | 0,8685 / 1,019 / 9.993 |
| NMI biner / ARI | 0,0337 / -0,0732 |
| NMI tag / ARI (n=2.100) | 0,0731 / 0,0181 |
| label acak (sanity) | NMI 0,0002 |
| cluster dominan | 68,6% jendela test, 95,1% alert test, 97,7% UNK |
| cluster kosong di test | 7 dari 15 |

Kesimpulan: klaster rapi secara geometri tetapi tidak selaras dengan label.
NMI tag turun dari 0,4826 (validasi) ke 0,0731 (test) - ini efek drift, bukan
kesalahan implementasi.

## E6 - pattern mining

Dilewati. Gerbang viabilitas E1 gagal (pra-alert sirkular 99,72%; populasi
pembuka badai hanya 968). Alasan dan bukti: `docs/notes/e6-patterns.md`.

## Batasan

- 68,45% event test memakai template yang tidak ada di train.
- Satu node menyumbang 43,7% alert.
- Pemilihan k tidak memberi sanksi cluster kosong; 7 dari 15 kosong di test.
- Silhouette tidak sebanding langsung antar-ruang fitur.
- Run GRU memakai lingkungan berbeda dari pin (torch 2.11.0+cu128, py3.11.9).
- Rantai preskursor tidak dijawab karena E6 dilewati.

## Reproduksi

```bash
python scripts/e0_setup.py --force
python scripts/e1_eda.py all --force
python scripts/e2_decision_support.py
python scripts/e3_preprocess.py --force
python scripts/e4_baselines.py --force
python scripts/e4_train_gru.py --device cuda --epochs 15
python scripts/e5_cluster.py
python scripts/e5_sensitivity.py
python scripts/e7_results.py --force
python -m pytest tests/ -q
```

Data mentah tidak di-commit; lihat `data/raw/README.md` untuk sumber dan
sitasi Loghub/Oliner-Stearley.
