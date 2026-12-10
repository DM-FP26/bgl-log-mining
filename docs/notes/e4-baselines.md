# E4 - Representasi dan baseline

Status: baseline selesai; pelatihan GRU didelegasikan ke laptop teman dan
belum masuk.
Tanggal: 2026-12-10
Branch: `eda-driven`

## Tujuan

Menetapkan batas bawah yang harus dilampaui model: prediksi event berikutnya
di dalam jendela. Tidak ada data test yang dibaca.

## Baseline (training dan validasi)

Sumber: `reports/tables/e4_baselines.csv`. Akurasi top-1 per posisi.

| model | split | semua | tanpa UNK | posisi berubah |
|---|---|---|---|---|
| majority | train | 51,40% | 51,50% | 3,39% |
| repeat-last | train | 88,82% | 88,83% | 0,00% |
| bigram | train | 91,17% | 91,16% | 26,37% |
| majority | validasi | 0,00% | 0,00% | 0,00% |
| repeat-last | validasi | 86,80% | 84,32% | 0,00% |
| bigram | validasi | 88,77% | 86,50% | 26,44% |

Jumlah posisi: 3.210.097 train, 698.407 validasi.

## Representasi hitungan

- TF-IDF di-fit pada train, SVD 64 dimensi.
- Variansi terjelaskan 94,8%.
- Disimpan di `artifacts/e4/tfidf_svd_train.npy` dan `..._validation.npy`
  (tidak di-commit).

## Temuan penting

- **majority jatuh ke 0% di validasi.** Template paling sering di train tidak
  muncul sama sekali di periode validasi. Frekuensi global tidak bisa dipakai
  lintas waktu.
- **repeat-last sudah 86,8% di validasi.** Event memang berulang di dalam
  jendela; model harus mengalahkan angka ini, bukan angka acak.
- **bigram hanya +1,97 poin** di atas repeat-last pada semua posisi, tetapi
  26,4% pada posisi yang berubah. Di situlah urutan benar-benar diuji.

## Pelatihan GRU

Kode: `scripts/e4_train_gru.py`. Aturan E2: train untuk fitting, validasi
untuk memilih epoch, test tidak disentuh (skrip tidak punya jalur test).

- checkpoint tiap epoch: `last.pt` (tulis atomik), `best.pt`, `history.csv`,
  `config.json`, `env.json`, `metrics.json`
- resume: `python scripts/e4_train_gru.py --resume artifacts/runs/e4_...`
- pemilihan epoch: top-1 validasi pada semua posisi
- kriteria pra-registrasi: minimal +2 poin di atas bigram pada validasi

Status: kode dan jalur resume sudah diuji lokal (CPU, sampel kecil, resume
melanjutkan epoch dengan benar). Angka resmi menunggu laptop GPU.

## Paket untuk teman

`python scripts/export_training_bundle.py` menghasilkan
`dist/e4_training_bundle.zip` (2,1 MB): windows, meta, vocab, manifest E3,
README berisi sha256, perintah, dan aturan "jangan sentuh test".

## Risiko

- GPU tidak bit-identik dengan CPU; environment dicatat di `env.json`.
- Jangan menilai model dari sampel kecil; jalur `--limit` hanya untuk pipa.
- Jika GRU gagal +2 poin, itu hasil negatif yang dilaporkan, bukan alasan
  menambah epoch sampai menang.

## Langkah berikutnya

Setelah run GPU masuk: isi `reports/tables/e4_metrics.json`, bandingkan dengan
baseline, lalu E5 memakai representasi yang dipilih di validasi.
