# Penamaan klaster (post-hoc)

Halaman kanonik untuk dua peta klaster bernama, keluaran interpretatif utama
dari pertanyaan project ini: **dapatkah log BGL dikelompokkan menjadi kelompok
yang bermakna?** Nama-nama ini adalah cara membaca hasil clustering, bukan
label evaluasi. Versi English: [`docs/en/cluster-names.md`](en/cluster-names.md).

## Yang ini apa dan bukan apa

- **Ini lapisan interpretasi post-hoc.** Nama diberikan setelah klaster E5 dan
  skenario D sudah terkomputasi. Tidak ada refit, tidak ada re-clustering,
  tidak ada test resmi yang dibaca ulang, dan tidak ada metrik baru.
- **Ini bukan ground-truth label dan bukan anotasi manusia atas jendela.**
  Tidak ada "human-labeled cluster" di project ini. Yang manusia lakukan adalah
  **mengaudit nama yang dibantu LLM** sebelum commit.
- **Nama tidak pernah dipakai** untuk training, pemilihan representasi, pemilihan
  k, threshold, atau evaluasi. Metrik E5 dihitung terhadap label alert/tag asli,
  bukan terhadap nama ini.
- **Dua peta terpisah.** Peta resmi (E5, test kronologis) dan peta skenario D
  (split acak, D_test) tidak boleh dipasangkan per baris. ID klaster k-means
  arbitrer per run: cluster resmi N dan cluster D N tidak berhubungan.
- **Klaster kosong tetap dinamai `Ghost Neighborhood`** sebagai penanda, bukan
  sebagai kelompok data. Di peta resmi, 6 dari 15 klaster kosong di test.

## Provenansi

- Generator: `scripts/e7_annex_e_cluster_naming.py`.
- Memo: [`decisions/MEMO-2026-12-15-cluster-naming.md`](decisions/MEMO-2026-12-15-cluster-naming.md).
- Sumber data: hanya tabel/artefak yang sudah ada (`e5_cluster_profiles.csv`,
  hasil skenario D). Test resmi tidak dibaca ulang.
- Prosedur: draf nama mekanis dari hierarki ringkasan; nama akhir **dibantu
  LLM, diaudit manusia** sebelum commit. Provenance ini juga tercatat di
  `results.json` → `exploratory_annex.E_cluster_naming.provenance`.
- Deviasi yang dicatat: profil resmi tidak menyimpan share tag dominan, jadi
  aturan ">60% tag" hanya dijalankan pada tabel skenario D.
- Reproduce: `python scripts/e7_annex_e_cluster_naming.py`.
- Bukti: `reports/tables/e_annex_official_cluster_names.csv`,
  `e_annex_scenarioD_cluster_names.csv`, `e_annex_e_summary.json`;
  `results.json` → `exploratory_annex.E_cluster_naming`.

## Peta resmi (E5 test, k=15)

| cluster | jendela | alert rate | UNK% | nama | alasan |
|---|---:|---:|---:|---|---|
| 0 | 2.992 | 0,0% | 0,1% | Kernel Muttering | template teratas `iar`/`dear` register dump dan `<EMPTY>`; 0% alert |
| 1 | 0 | - | - | Ghost Neighborhood | kosong di test |
| 2 | 0 | - | - | Ghost Neighborhood | kosong di test |
| 3 | 2.047 | 2,9% | 12,5% | Correctable-Hardware Noise | `CE sym` + DDR "detected and corrected"; 2,9% alert |
| 4 | 0 | - | - | Ghost Neighborhood | kosong di test |
| 5 | 0 | - | - | Ghost Neighborhood | kosong di test |
| 6 | 227 | 0,0% | 1,5% | FPU Alignment Spam | exception alignment floating point dominan; 0% alert |
| 7 | 666 | 10,1% | 3,8% | Debugger Death | `ciod pollControlDescriptors` "debugger died" + `<EMPTY>`; 10,1% alert |
| 8 | 16.107 | 11,9% | 97,7% | The Drift Blob | 97,7% event UNK; `rts` "kernel terminated" + sup kosakata masa depan; 68,6% jendela test |
| 9 | 0 | - | - | Ghost Neighborhood | kosong di test |
| 10 | 270 | 18,5% | 18,2% | Node-Card Health Broadcast | "Node card status: no ALERTs are active"; 18,5% alert |
| 11 | 0 | - | - | Ghost Neighborhood | kosong di test |
| 12 | 19 | 0,0% | 17,2% | Planned Maintenance | `PrepareForService` LinkCard shutdown; 0% alert; 19 jendela |
| 13 | 1.157 | 0,4% | 0,1% | Self-Healing Memory | instruction cache parity + DDR "detected and corrected"; 0,35% alert |
| 14 | 2 | 0,0% | 5,0% | Power Miscellany | power module not accessible + `Ido` packet timeout; 2 jendela |

## Peta skenario D (D_test, k=15 sebanding)

| cluster | jendela | alert rate | UNK% | tag dominan (share) | nama | alasan |
|---|---:|---:|---:|---|---|---|
| 0 | 1.000 | 6,6% | 3,7% | KERNRTSP (0.55) | Kernel Response, Mixed | share KERNRTSP 0.55, tanpa mayoritas; 6,6% alert |
| 1 | 8.672 | 0,8% | 0,0% | KERNDTLB (0.93) | DTLB Error Background | share KERNDTLB 0.93; 0,01% UNK; hanya 0,8% alert, badai yang sunyi |
| 2 | 1.274 | 0,7% | 0,0% | APPSEV (1.00) | App-Severity Events | share APPSEV 1.00; 0,7% alert |
| 3 | 1.738 | 0,0% | 0,0% | none (-) | Silent Background | tanpa tag alert; 0% alert; 1.738 jendela |
| 4 | 1.193 | 3,6% | 0,2% | KERNMC (0.44) | Machine-Check Haze | share KERNMC 0.44, mayoritas lemah; 3,6% alert |
| 5 | 592 | 0,0% | 0,0% | none (-) | Silent Background | tanpa tag alert; 0% alert |
| 6 | 453 | 1,3% | 0,0% | APPUNAV (0.83) | Service Unavailable | share APPUNAV 0.83; 1,3% alert |
| 7 | 855 | 92,3% | 0,0% | KERNDTLB (1.00) | DTLB Alert Storm | share KERNDTLB 1.00; 92,3% jendela alert |
| 8 | 822 | 1,0% | 0,1% | KERNTERM (0.75) | Kernel Terminations | share KERNTERM 0.75; 1,0% alert |
| 9 | 338 | 0,6% | 0,0% | KERNRTSP (0.50) | Kernel Response, Quiet | share KERNRTSP 0.50; 0,6% alert |
| 10 | 311 | 95,8% | 0,0% | KERNSTOR (1.00) | Storage Alert Cluster | share KERNSTOR 1.00; 95,8% jendela alert |
| 11 | 1.177 | 17,4% | 0,2% | APPSEV (0.50) | App-Severity Mixed | share APPSEV 0.50, tanpa mayoritas; 17,4% alert |
| 12 | 1.358 | 16,9% | 0,0% | KERNMNTF (0.57) | Maintenance Notices | share KERNMNTF 0.57; 16,9% alert |
| 13 | 304 | 18,4% | 0,0% | KERNSTOR (0.95) | Storage Warnings | share KERNSTOR 0.95; 18,4% alert |
| 14 | 130 | 19,2% | 0,1% | APPREAD (0.96) | Read Errors | share APPREAD 0.96; 19,2% alert |

## Kontras agregat

| ukuran | resmi (kronologis) | skenario D (acak) |
|---|---:|---:|
| klaster kosong | 6 dari 15 | 0 dari 15 |
| share cluster terbesar | 68,6% jendela | 42,9% jendela |
| share UNK cluster tertinggi | 97,7% | 3,7% |
| cluster dengan >60% jendela alert | 0 | 2 (92,3% dan 95,8%) |

## Cara membaca

Peta resmi menunjukkan batasannya langsung: satu **The Drift Blob** berisi
68,6% jendela test dengan 97,7% UNK, enam **Ghost Neighborhood**, sisanya genre
latar. Artinya di masa depan yang bergeser, clustering mengelompokkan
*ketidakasingan kosakata*, bukan makna. Peta D pada k yang sama menunjukkan
apa yang ditemukan mesin yang sama ketika masa depan tidak melenceng: tipe
kegagalan yang jelas, dua klaster 92-96% alert.

## Jangan diklaim

- Jangan menyebut nama ini ground-truth label atau "label manusia".
- Jangan memakai nama untuk menghitung akurasi/NMI atau memilih model.
- Jangan memasangkan cluster id resmi dengan cluster id D.
- Jangan membaca peta D sebagai performa produksi (itu split acak pra-test).
