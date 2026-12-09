# E1 - EDA

Status: selesai
Tanggal: 2026-12-09
Branch: `eda-driven`

## Tujuan

Mengukur data untuk mendukung setiap baris tabel keputusan E2. Tidak ada
parameter pipeline yang dikunci di sini. Mask yang dipakai masih sementara.

## Perintah

```bash
python scripts/e1_eda.py prep --force      # 31 detik, tulis parquet + tabel
python scripts/e1_eda.py analyse           # sepuluh analisis
python scripts/e1_eda.py analyse --only 3 4
python scripts/e1_eda.py all --sample 200000 --force   # jalur cepat
```

Keluaran: `reports/tables/e1_*.csv`, `reports/figures/e1_*.png`,
ringkasan angka di `reports/tables/e1_findings.json`.

Catatan: log memakai waktu lokal (UTC-7). Konversi `epoch` ke UTC membuat
stempel waktu bergeser +7 jam. Angka durasi tidak terpengaruh.

## Temuan dan keputusan yang didukung

| # | Temuan | Angka | Keputusan yang dibantu |
|---|---|---|---|
| 1 | Aliran kronologis, 215 hari, tanpa hari kosong | celah antar-baris p50 0,026 s, p99 2,09 s, max 49 jam; 17.336 celah > 60 s, 1.006 > 1 jam; total 4.981 jam di celah > 60 s | batas split, gap train/validasi/test |
| 2 | Data kotor sedikit tapi nyata | 10 baris lanjutan tak terurai, 4 baris duplikat persis, 8 baris non-ASCII, 306 baris tanpa node-repeat, 8 node-repeat rusak, 34.470 pesan kosong, 314 node `-`, 27.039 `UNKNOWN_LOCATION`, baris terpanjang 928 karakter | aturan parser, kebijakan `<EMPTY>`, pembersihan |
| 3 | Label adalah tag baris, bukan severity | 348.460 alert (7,34%); 41 tag; `KERNDTLB` 43,8%, lima teratas 92,0%; 10 tag < 10 baris; level alert: `FATAL` 348.398, `FAILURE` 62; hanya 40,7% baris `FATAL` yang alert | definisi label, pilihan metrik, apakah severity dipakai |
| 4 | Alert sangat meledak, dominan dari satu node | median jeda antar-alert 0,10 s, p90 0,22 s; pada ambang 60 s: 968 burst, maksimum 152.183 alert (satu burst); 99,9% alert ada di burst multi-alert | aturan jendela dan label, desain pra-alert, penanganan dominasi satu node |
| 5 | Alert menumpuk di waktu dan sumber | Juni 2005: 224.979 alert (64,6%), Januari 2006: 473; 31.375 node alert, 10 teratas 44,1%, satu node 43,7%; `KERNEL` 81,6%, `APP` 18,3% | strategi split, kontrol confound, stratifikasi |
| 6 | Pesan sangat bervariasi di permukaan | 358.352 pesan unik persis, 4.372 template sementara (rasio 82x); 73,8% baris berbeda dari sampel template; panjang p50 26, p99 180, maks 838; 34.470 kosong | cakupan mask, metode template, kebijakan pesan kosong |
| 7 | Kosakata terus bertambah sepanjang waktu | 31 minggu; hanya 162 template muncul di minggu pertama; 3.967 dari 4.372 template baru muncul setelah hari ke-30; 57,4% baris memakai template minggu pertama; novelty minggu terakhir 23,9% | kebijakan kosakata, kebijakan event tak dikenal, peringatan split kronologis |
| 8 | Jendela berbasis event | ukuran 10 sampai 240 event, langkah setengah dan penuh; jendela berisi alert 8,2% sampai 11,7%; label campuran 1,5% sampai 6,1%; semua-alert 6,7% turun ke 5,6% | ukuran jendela, langkah, aturan label |
| 9 | Pra-alert hampir selalu sirkular | 99,7% alert punya alert lain dalam 60 detik sebelumnya (rata-rata 658); dalam 300 detik 99,8% (rata-rata 2.269) | definisi pra-alert, definisi kontrol, larangan kontrol seragam |
| 10 | Viabilitas pola meragukan | template teratas `generating core` 1,7 juta baris dengan alert rate 0; tiga template alert-only: `data TLB error interrupt` 152.734, `data storage interrupt` 63.493, `ciod ... error` 26.546; lift pasangan sampai 231 tetapi hanya pada 66 menit | apakah pattern mining dilanjutkan, kontrol berpasangan waktu |

## Catatan dan risiko

- Satu node, `R30-M0-N9-C:J16-U01`, menyumbang 152.185 alert (43,7%). Setiap
  klaim tentang pola alert harus menyebut ini; tanpa itu hasil clustering
  akan didominasi satu sumber.
- Label hampir identik dengan level `FATAL`, tetapi tidak sama: 62 alert
  berlevel `FAILURE` dan 59,3% baris `FATAL` bukan alert.
- Template adalah hasil kanonisasi sementara (angka, hex, MAC, IP, node),
  bukan keputusan E2. 4.372 template adalah batas atas kasar.
- Celah waktu terbesar 49 jam. Split harus memakai gap, bukan hanya potong
  persentase.
- Analisis 8 dan 9 memakai urutan baris apa adanya. Delapan baris dengan
  stempel waktu identik tidak mempengaruhi arah temuan.

## Keluaran

- `data/interim/e1_events.parquet` (tidak di-commit), 4.747.953 baris terurai
- `reports/tables/e1_01` sampai `e1_10` dan `e1_templates.csv`
- `reports/figures/e1_01`, `e1_03`, `e1_04`, `e1_05`, `e1_07`
- `reports/tables/e1_findings.json`

## Langkah berikutnya

E2: isi tabel keputusan 15 baris dengan bukti dari `reports/tables/e1_*`,
lalu tanda tangan sebelum E3.
