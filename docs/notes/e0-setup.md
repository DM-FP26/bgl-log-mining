# E0 - Setup dan verifikasi dataset

Status: selesai
Tanggal: 2026-12-09
Branch: `eda-driven`

## Tujuan

Membuktikan bahwa log BGL dan lingkungan kerja dapat dipercaya sebelum
analisis apa pun dimulai. Tidak ada analisis isi pesan pada tahap ini.

## Masukan

- `data/raw/BGL.log` (709 MB, ASCII/UTF-8 valid), tidak di-commit.
- `configs/base.toml` berisi seed, path, dan angka publikasi Loghub.

## Perintah

```bash
python scripts/e0_setup.py --force     # scan penuh, tulis manifest
python scripts/e0_setup.py             # idempoten, pakai manifest lama
python scripts/e0_setup.py --sample    # 200.000 baris pertama
```

Lama jalan scan penuh: sekitar 10 detik.

## Hasil

Sumber angka: `reports/tables/e0_dataset_manifest.json`.

| Metrik | Nilai lokal | Angka publikasi Loghub | Selisih |
|---|---|---|---|
| jumlah baris | 4.747.963 | 4.747.963 | 0,0000% |
| jumlah alert (label bukan `-`) | 348.460 | 348.460 | 0,0000% |
| jumlah non-alert (label `-`) | 4.399.503 | turunan | - |

Pemeriksaan tambahan:

| Pemeriksaan | Hasil |
|---|---|
| SHA-256 | `666130b15ef44eb32fd02bd053e6c6e007c37696b5e7e8b9d8e45b729876a5d2` |
| rentang waktu | 2005-06-03 15.42.50 sampai 2006-01-04 08.00.05 (214,679 hari) |
| urutan waktu | 0 baris tidak monoton |
| timestamp identik berurutan | 8 baris |
| encoding | UTF-8 valid, 0 baris butuh penggantian karakter |
| akhir baris | LF murni, 0 baris CRLF |
| jumlah field per baris | minimal 9, maksimal 102 |
| pesan kosong (tepat 9 field) | 34.470 baris |
| jumlah tag alert | 41 |

Pesan kosong didefinisikan sebagai baris yang berhenti tepat setelah field
level (`RAS KERNEL INFO`), tanpa isi pesan.

## Keputusan

Tidak ada keputusan pipeline pada E0. Yang dicatat hanya identitas dataset
dan lingkungan. Semua parameter tetap menunggu E2.

## Catatan dan risiko

- Delapan baris berbagi timestamp mikrodetik dengan baris sebelumnya. Urutan
  antar baris tersebut tidak dapat diverifikasi dari isi file. Perlu
  diperhatikan saat menyusun jendela di E3.
- Tiga tag alert terbesar: `KERNDTLB` (152.734), `KERNSTOR` (63.491),
  `APPSEV` (49.651). Distribusi label lengkap menyusul di E1.
- Gate lulus: selisih kedua angka publikasi 0%, jauh di bawah batas 1%.

## Keluaran

- `reports/tables/e0_dataset_manifest.json`
- `reports/tables/e0_dataset_manifest_sample.json`
- `reports/results.json` (kontrak kosong)
- `docs/decisions/DECISION-LOG.md` (kerangka kosong)
- `configs/base.toml`, `.gitignore`, `README.md`

## Langkah berikutnya

E1: sepuluh analisis EDA sesuai `docs/V2-SPEC.md` bagian 4.
