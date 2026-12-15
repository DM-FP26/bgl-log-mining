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
| cluster kosong di test | 6 dari 15 |

Kesimpulan: klaster rapi secara geometri tetapi tidak selaras dengan label.
NMI tag turun dari 0,4826 (validasi) ke 0,0731 (test) - ini efek drift, bukan
kesalahan implementasi.

## E6 - pattern mining

Dilewati. Gerbang viabilitas E1 gagal (pra-alert sirkular 99,72%; populasi
pembuka badai hanya 968). Alasan dan bukti: `docs/notes/e6-patterns.md`.

## Batasan

- 68,45% event test memakai template yang tidak ada di train.
- Satu node menyumbang 43,7% alert.
- Pemilihan k tidak memberi sanksi cluster kosong; 6 dari 15 kosong di test.
- Silhouette tidak sebanding langsung antar-ruang fitur.
- Run GRU memakai lingkungan berbeda dari pin (torch 2.11.0+cu128, py3.11.9).
- Rantai preskursor tidak dijawab karena E6 dilewati.

## Lampiran - cek skenario E2 (eksploratif)

Sudah didaftarkan di log keputusan sebagai baris skenario A/B/C dan
dijalankan setelah pembekuan; skenario D menyusul sebagai memo bertanggal
(jalur amandemen yang sah). Semua isi lampiran ini eksploratif: split test
resmi tidak pernah dibaca ("test" skenario D adalah irisan acak dari jendela
train+validasi resmi), dan tidak ada angka di sini yang mengubah konfigurasi
yang dilaporkan. Tabel:
`reports/tables/e7_annex_a_windows.csv`, `e7_annex_b_nodes.csv`,
`e7_annex_c_masks.csv`, `e7_annex_d_*.csv`; kesimpulan:
`e7_annex_summary.json` dan `e7_annex_d_summary.json`. Pemindaian
ulang lampiran mereproduksi `windows_X` terkunci secara persis, jadi semua
perbandingan dimulai dari pipeline beku.

**A - ukuran jendela 20 / 30 / 60** (baseline + TF-IDF/SVD; GRU tidak
dilatih ulang):

| ukuran | jendela val | bigram top-1 | peringkat | k terbaik SVD | silhouette val |
|---|---|---|---|---|---|
| 20 | 36.125 | 0,8877 | bigram > repeat-last > majority | 19 | 0,6938 |
| 30 | 24.083 | 0,8877 | bigram > repeat-last > majority | 17 | 0,6413 |
| 60 | 12.041 | 0,8877 | bigram > repeat-last > majority | 18 | 0,6881 |

Baris ukuran 30 mereproduksi angka validasi terkunci sampai digit terakhir,
jadi perbandingannya jujur. Peringkat baseline tidak pernah berubah: 30
bukan pilihan di ujung pisau.

**B - ablation node badai** (jendela yang didominasi node 43,7% alert
R30-M0-N9-C:J16-U01 dihapus dari, atau dibatasi di dalam, pemfitinan
clustering; dievaluasi pada split validasi penuh):

| representasi | varian | NMI biner val | NMI tag val | share cluster dominan | jendela alert di dalamnya |
|---|---|---|---|---|---|
| GRU k=15 | penuh | 0,0759 | 0,4826 | 35,5% | 0,0% |
| GRU k=15 | hapus | 0,0778 | 0,5014 | 35,4% | 0,0% |
| GRU k=15 | batas | 0,0814 | 0,5617 | 35,4% | 0,0% |
| TF-IDF+SVD k=17 | penuh | 0,0845 | 0,2306 | 45,6% | 94,4% |
| TF-IDF+SVD k=17 | hapus | 0,0912 | 0,5364 | 61,9% | 65,5% |
| TF-IDF+SVD k=17 | batas | 0,1065 | 0,4313 | 34,6% | 0,0% |

Baris "penuh" mereproduksi tabel sensitivitas beku secara persis. Node
badai tidak mendominasi satu pun jendela validasi - alert-nya semua ada di
train - dan menghapusnya dari pemfitinan justru menaikkan NMI validasi
sedikit untuk kedua representasi. Di validasi, gambaran clustering karena
itu tidak ditopang oleh badai. Dominasi badai di split test (95,1% alert
test di cluster dominan) tetap batasan yang dinyatakan; lampiran ini tidak
membuktikan maupun membantahnya di test, karena test tidak dibaca lagi.

**C - masker mati** (pesan persis sebagai pengganti template termasker;
aturan kosakata, ukuran jendela, dan resep sama; tiap representasi pada
k terpilihnya sendiri di validasi):

| tampilan | masked (terkunci) | pesan persis |
|---|---|---|
| ukuran kosakata (jumlah train >= 5) | 921 | 65.319 |
| share UNK validasi | 19,44% | 70,55% |
| bigram top-1, semua | 0,8877 | 0,8359 |
| bigram top-1, tanpa UNK | 0,8650 | 0,5218 |
| repeat-last top-1, semua | 0,8680 | 0,8133 |
| k terbaik SVD / silhouette val | 17 / 0,6413 | 7 / 0,7634 |
| NMI biner validasi | 0,0845 | 0,0000 |

Masking membantu. Pesan persis meledakkan kosakata 71 kali, mendorong UNK
validasi dari 19% ke 71%, memangkas 5,2 poin bigram top-1, dan klaster yang
dihasilkan tidak punya keselarasan label biner sama sekali. Silhouette yang
lebih tinggi untuk pesan persis bukan bukti representasi yang lebih baik -
silhouette tidak sebanding antar-ruang fitur (batasan yang dinyatakan),
dan NMI mengatakan klaster pesan persis tidak melacak apa pun.

**D - diagnostik split acak** (memo bertanggal 2026-12-14; jendela layak:
134.776 jendela train+validasi resmi, test resmi tidak disentuh). Jendela
sama, konfigurasi model sama, masking sama, prosedur k sama - satu
perubahan: split-nya acak, bukan kronologis, sehingga "masa depan" tidak
lagi melenceng dari masa lalu. Kalau drift sang pelaku, hasil negatif harus
menguap. Menguap, pada k=15 yang sebanding:

| tampilan | E5 resmi (test kronologis) | skenario D (D_test acak, k=15) |
|---|---|---|
| share UNK antar event | 68,45% | 0,21% |
| NMI tag GRU | 0,0731 | 0,7322 |
| NMI biner GRU | 0,0337 | 0,1427 |
| NMI tag TF-IDF+SVD | tidak dinilai di test | 0,1741 (k=16) |

Pada k terpilih versi D sendiri (k=20), GRU mencapai NMI tag 0,7521 dan
biner 0,1489. Kosakata dibangun ulang dari D_train saja (1.816 id).
Kesimpulan, sesuai memo: representasinya tidak pernah rusak - **masa
depannya yang rusak**. Drift naik status dari "penjelasan terbaik kami"
menjadi "sebab yang terbukti". Catatan: D adalah split acak pra-test, bukan
estimasi performa produksi; D tidak membatalkan E5; dan keselarasan biner
tetap lemah (0,14) bahkan tanpa drift - struktur tag bertahan, sinyal
alert/non-alert sebagian besar tidak.

**E - penamaan klaster post-hoc** (lapisan interpretasi: tanpa refit, tanpa
re-clustering, split test resmi tidak dibaca ulang - yang dinamai adalah
profil E5 yang sudah terkomputasi). Nomor klaster bersifat arbitrer per run
k-means, jadi id klaster resmi dan id klaster D tidak berhubungan; kedua peta
disajikan terpisah, tidak pernah dipasangkan per baris. Tabel lengkap, draft
mekanis, dan provenance "dibantu LLM, diaudit manusia":
`docs/decisions/MEMO-2026-12-15-cluster-naming.md`.

| ukuran | resmi (kronologis) | skenario D (acak) |
|---|---:|---:|
| cluster kosong | 6 dari 15 | 0 dari 15 |
| share cluster terbesar | 68,6% jendela | 42,9% jendela |
| share UNK cluster tertinggi | 97,7% | 3,7% |
| cluster dengan >60% jendela alert | 0 | 2 (92,3% dan 95,8%) |

**Tabel E.1 — Peta resmi (embedding resmi, k=15)**
sumber: `reports/tables/e_annex_official_cluster_names.csv`

| Cluster | Windows | Alert Rate | UNK Share | Human Name | Rationale |
|---:|---:|---:|---:|---|---|
| 0 | 2,992 | 0.00% | 0.14% | **Kernel Muttering** | top templates are iar/dear register dumps and <EMPTY>; 0% alert windows |
| 1 | 0 | — | — | **Ghost Neighborhood** | empty on test (0 windows) |
| 2 | 0 | — | — | **Ghost Neighborhood** | empty on test (0 windows) |
| 3 | 2,047 | 2.88% | 12.47% | **Correctable-Hardware Noise** | CE sym + DDR 'detected and corrected' templates; 2.9% alert windows |
| 4 | 0 | — | — | **Ghost Neighborhood** | empty on test (0 windows) |
| 5 | 0 | — | — | **Ghost Neighborhood** | empty on test (0 windows) |
| 6 | 227 | 0.00% | 1.53% | **FPU Alignment Spam** | floating point alignment exceptions dominate; 0% alert windows |
| 7 | 666 | 10.06% | 3.83% | **Debugger Death** | ciod pollControlDescriptors 'debugger died' + <EMPTY>; 10.1% alert windows |
| 8 | 16,107 | 11.92% | 97.69% | **The Drift Blob** | 97.7% UNK events; rts 'kernel terminated' + future-vocabulary soup; 68.6% of test windows |
| 9 | 0 | — | — | **Ghost Neighborhood** | empty on test (0 windows) |
| 10 | 270 | 18.52% | 18.19% | **Node-Card Health Broadcast** | 'Node card status: no ALERTs are active' templates; 18.5% alert windows |
| 11 | 0 | — | — | **Ghost Neighborhood** | empty on test (0 windows) |
| 12 | 19 | 0.00% | 17.19% | **Planned Maintenance** | PrepareForService LinkCard shutdowns; 0% alerts; 19 windows |
| 13 | 1,157 | 0.35% | 0.11% | **Self-Healing Memory** | instruction cache parity + DDR errors 'detected and corrected'; 0.35% alerts |
| 14 | 2 | 0.00% | 5.00% | **Power Miscellany** | power module not accessible + Ido packet timeout; 2 windows |

**Tabel E.2 — Peta skenario D (`gru64_d_fixed`, k=15)**
sumber: `reports/tables/e_annex_scenarioD_cluster_names.csv`

| Cluster | Windows | Alert Window Rate | Dominant Tag (share) | Human Name | Rationale |
|---:|---:|---:|---|---|---|
| 0 | 1,000 | 6.60% | KERNRTSP (0.55) | **Kernel Response, Mixed** | KERNRTSP share 0.55, no majority; 6.6% alert windows |
| 1 | 8,672 | 0.81% | KERNDTLB (0.93) | **DTLB Error Background** | KERNDTLB share 0.93; 0.01% UNK; only 0.8% alert windows - the silent storm |
| 2 | 1,274 | 0.71% | APPSEV (1.00) | **App-Severity Events** | APPSSEV share 1.00; 0.7% alert windows |
| 3 | 1,738 | 0.00% | — | **Silent Background** | no alert tags; 0% alert windows; 1,738 windows |
| 4 | 1,193 | 3.60% | KERNMC (0.44) | **Machine-Check Haze** | KERNMC share 0.44, weak majority; 3.6% alert windows |
| 5 | 592 | 0.00% | — | **Silent Background** | no alert tags; 0% alert windows |
| 6 | 453 | 1.32% | APPUNAV (0.83) | **Service Unavailable** | APPUNAV share 0.83; 1.3% alert windows |
| 7 | 855 | 92.28% | KERNDTLB (1.00) | **DTLB Alert Storm** | KERNDTLB share 1.00; 92.3% of windows are alert windows |
| 8 | 822 | 0.97% | KERNTERM (0.75) | **Kernel Terminations** | KERNTERM share 0.75; 1.0% alert windows |
| 9 | 338 | 0.59% | KERNRTSP (0.50) | **Kernel Response, Quiet** | KERNRTSP share 0.50; 0.6% alert windows |
| 10 | 311 | 95.82% | KERNSTOR (1.00) | **Storage Alert Cluster** | KERNSTOR share 1.00; 95.8% alert windows |
| 11 | 1,177 | 17.42% | APPSEV (0.50) | **App-Severity Mixed** | APPSSEV share 0.50, no majority; 17.4% alert windows |
| 12 | 1,358 | 16.94% | KERNMNTF (0.57) | **Maintenance Notices** | KERNMNTF share 0.57; 16.9% alert windows |
| 13 | 304 | 18.42% | KERNSTOR (0.95) | **Storage Warnings** | KERNSTOR share 0.95; 18.4% alert windows |
| 14 | 130 | 19.23% | APPREAD (0.96) | **Read Errors** | APPREAD share 0.96; 19.2% alert windows |

Nama-nama peta resmi menceritakan batasannya langsung: satu **Drift Blob**
(97,7% kosakata tak pernah dilihat), **Ghost Neighborhoods** (6 kosong), dan
genre latar (**Kernel Muttering**, **FPU Alignment Spam**, **Self-Healing
Memory**, **Debugger Death**, **Node-Card Health Broadcast**, **Planned
Maintenance**, **Power Miscellany**). Peta D pada k yang sama menamai tipe
kegagalan yang dipakai mesin sendiri: **DTLB Error Background** dan
kembarannya yang berteriak **DTLB Alert Storm** (92,3% jendela alert),
**Storage Alert Cluster** (95,8%), **Kernel Terminations**, **Service
Unavailable**, **Read Errors**, **Maintenance Notices**. Algoritma sama, k
sama - hanya masa depannya yang pindah.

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
python scripts/e7_annex_scenarios.py
python scripts/e7_annex_d_random_split.py
python scripts/e7_annex_e_cluster_naming.py
python scripts/e7_results.py --force
python -m pytest tests/ -q
```

Data mentah tidak di-commit; lihat `data/raw/README.md` untuk sumber dan
sitasi Loghub/Oliner-Stearley.
