# E4 - Representasi dan baseline

Status: selesai. Hasil model urutan: **negatif** terhadap pra-registrasi.
Tanggal: 2026-12-13
Branch: `eda-driven`

## Tujuan

Menyiapkan dua kandidat representasi untuk pertanyaan inti clustering:
TF-IDF+SVD(64) dan embedding GRU. Sebagai pemeriksaan pendukung, E4 menguji
prediksi event berikutnya: seberapa jauh model urutan mengalahkan baseline
murah.

## Perintah

```bash
python scripts/e4_baselines.py --force     # baseline + TF-IDF/SVD
python scripts/e4_train_gru.py --device cuda --epochs 15
python -m pytest tests/ -q
```

Latihan GRU dijalankan di laptop anggota tim (GPU), bukan di mesin ini.

## Baseline (validasi, top-1 prediksi event berikutnya)

| model | semua posisi | tanpa UNK | posisi berubah |
|---|---|---|---|
| majority_next | 0.0000 | 0.0000 | 0.0000 |
| repeat_last | 0.8680 | 0.8432 | 0.0000 |
| bigram | **0.8877** | **0.8650** | **0.2644** |

`majority_next` di validasi 0 karena label paling sering di train tidak muncul
sebagai event berikutnya di validasi. Baseline yang perlu dikalahkan: bigram.

## GRU

| run | epoch terbaik | semua posisi | tanpa UNK | posisi berubah |
|---|---|---|---|---|
| `e4_20261210_201742` | 7 dari 15 | 0.8961 | 0.8762 | 0.3678 |
| selisih vs bigram | | **+0.0084** | +0.0112 | +0.1034 |

Ambang pra-registrasi: selisih minimal **+0.02** pada semua posisi.
Hasil: **+0.0084**, gagal. Model urutan **tidak** lolos.

Posposisi berubah naik +0.1034 (10,3 poin). Itu sinyal nyata bahwa GRU
menangkap urutan lokal, tetapi bukan kriteria yang didaftarkan lebih dulu,
jadi dilaporkan sebagai temuan sekunder, bukan kemenangan.

## Verifikasi

Run berasal dari zip yang dikirim anggota tim. Yang diperiksa:

| pemeriksaan | hasil |
|---|---|
| `best.pt` dimuat di torch 2.15.0+cpu | berhasil |
| evaluasi ulang pada data validasi kita | 0.8961 / 0.8762 / 0.3678, sama persis |
| `config.json` | cocok dengan default E2 (15 epoch, 256 batch, lr 1e-3, 32/64, vocab 921) |
| baseline bigram di `metrics.json` | sama dengan `e4_baselines.csv` sampai 4 desimal |
| `test_used` | false |
| sha256 zip / best.pt | `0911b4fc...` / `aed13983...` |

Batch pertama epoch 1 kehilangan satu epoch karena bug `model.train()`.
Itu bug kami, sudah diperbaiki di commit `8fd0738` dan run memakai patch yang
sama. Bukan run hasil resume.

## Lingkungan

| | run GPU | pin proyek |
|---|---|---|
| Python | 3.11.9 | 3.12 |
| torch | 2.11.0+cu128 | 2.15.0 |
| numpy | 2.4.6 | 2.5.5 |
| perangkat | RTX 5060 Laptop, CUDA 12.8 | CPU |

Perbedaan ini dicatat, tidak disembunyikan. Checkpoint tetap dapat dimuat dan
angka tereproduksi di torch 2.15, tetapi run tidak bit-identik dengan
lingkungan pin.

## Risiko dan catatan

- Kemenangan +0.84 poin kecil; sebagian besar keunggulan datang dari posisi
  berubah, yang hanya 13% dari posisi target.
- Baseline bigram sangat kuat (0.8877). Itu temuan tersendiri: data ini
  didominasi event berulang, bukan urutan panjang.
- Tidak ada angka test di tahap ini. Test belum disentuh sekali pun.

## Keluaran

- `reports/tables/e4_baselines.csv`
- `reports/tables/e4_representations.json`
- `reports/tables/e4_gru_validation.json`
- `reports/tables/e4_summary.csv`, `e4_gru_history.csv`
- run mentah di `artifacts/runs/e4_20261210_201742/` (tidak di-commit)

## Langkah berikutnya

E5 menjawab pertanyaan inti clustering dengan dua kandidat representasi yang
sudah dipra-registrasi: TF-IDF+SVD(64) dan embedding GRU. Kegagalan GRU pada
kriteria prediksi next-event tidak membatalkan embedding-nya sebagai kandidat
clustering; E5 memilih di antara keduanya di validasi (hasil: embedding GRU
k=15, silhouette 0.7562 vs TF-IDF+SVD k=17, 0.6413).
