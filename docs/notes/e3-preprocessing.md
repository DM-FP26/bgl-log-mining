# E3 - Preprocessing

Status: selesai
Tanggal: 2026-12-09
Branch: `eda-driven`

## Tujuan

Mengimplementasikan tabel E2 tanpa menambah parameter. Semua aturan di sini
berasal dari `docs/decisions/DECISION-LOG.md`.

## Peta keputusan ke kode

| Keputusan E2 | Modul |
|---|---|
| parser struktural, 10 baris rusak dibuang, `<EMPTY>` | `src/bgllog/parsing.py` |
| mask angka, hex, MAC, IP, node | `src/bgllog/masking.py` |
| template deterministik, kosakata dari train saja | `src/bgllog/vocab.py` |
| split kronologis dengan celah minimal 1 jam | `src/bgllog/split.py` |
| jendela 30 event, langkah 30 | `src/bgllog/windowing.py` |
| orkestrasi dan keluaran | `scripts/e3_preprocess.py` |

## Perintah

```bash
python scripts/e3_preprocess.py --force
python scripts/e3_preprocess.py --sample 200000 --force
python -m pytest tests/ -q
```

Waktu jalan penuh: 57 detik.

## Keluaran

- `data/processed/windows_X.npy` - 158.263 x 30, id template int32, tidak di-commit
- `data/processed/windows_meta.parquet` - split, waktu awal/akhir, jumlah alert, label
- `data/processed/vocab.json` - 921 entri termasuk `<UNK>` id 0
- `reports/tables/e3_manifest.json` - semua angka penerimaan

## Penerimaan

| Pemeriksaan | Hasil |
|---|---|
| baris terbaca | 4.747.953 dari 4.747.963 (10 baris lanjutan dibuang) |
| pesan kosong | 34.470, disimpan sebagai `<EMPTY>` |
| jumlah template | 4.372, sama dengan E1 (selisih 0,0000%) |
| kosakata | 921 id: `<UNK>` + 920 template dengan minimal 5 kemunculan di train |
| split train / validasi / test | 3.320.804 / 722.517 / 704.632 event |
| jendela | 110.693 / 24.083 / 23.487, total 158.263 |
| jendela positif | 8,81% keseluruhan (train 9,15%, validasi 7,08%, test 8,94%) |
| UNK di val / test | 19,44% / 68,45% |
| kebocoran | tidak ada event di dua split; batas dipotong di celah minimal 1 jam |
| tes | 24 lulus |

## Risiko dan catatan

- UNK di test 68,45% bukan kesalahan: itu drift yang sudah diukur di E1.7.
  Semua metrik E4-E5 wajib dilaporkan dua kali, dengan dan tanpa UNK.
- `--sample` tidak memakai toleransi template penuh; jalur itu hanya untuk
  memeriksa pipa, bukan hasil.
- `vocab.json` memuat template ter-mask, bukan pesan asli, jadi aman di-commit.
- Tidak ada angka test yang dipakai untuk memilih apa pun di E3.

## Langkah berikutnya

E4: baseline dan representasi, memakai `windows_X.npy` dan `windows_meta.parquet`
apa adanya.
