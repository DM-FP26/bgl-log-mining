# S06. Klasterisasi jendela log

## Apa yang dilakukan
Kami mengelompokkan jendela log berdasarkan embedding, yaitu sidik jari angka dari urutan event. K-Means membagi jendela menjadi sejumlah kelompok; ibarat mengelompokkan daftar belanja yang mirip tanpa diberi nama kelompok sejak awal. Kami membandingkan embedding LSTM dan GRU dengan bag-of-events dan TF-IDF+SVD. HDBSCAN dipakai sebagai pemeriksaan tambahan, sedangkan peta UMAP membantu melihat sampel data.

## Kenapa dilakukan begitu
Nilai k dipilih dari data validasi, bukan data tes, agar pengujian tetap adil. Silhouette mengukur seberapa terpisah kelompok—seperti jarak antarmeja—sedangkan NMI/ARI membandingkan kelompok dengan label alert asli.

Sebelum clustering, event yang tidak dikenal diproyeksikan ke template latih yang teksnya paling mirip (OOV backoff, kemiripan karakter n-gram, ambang kosinus 0,4; 127 dari 157 template baru). Tanpa proyeksi ini, 60,5% token uji menjadi UNK dan embedding RNN didominasi token yang nyaris tidak dilatih (UNK di data latih hanya 0,002%). Setelah proyeksi, UNK uji turun ke 25,1%. Proyeksi hanya memakai teks pesan dan template latih, bukan label atau statistik data uji.

Pemilihan representasi deep memakai silhouette validasi: GRU 0,7226 dan LSTM 0,7098. Selisih 0,0128 di luar toleransi 0,01, sehingga GRU menjadi representasi utama dengan k=24; LSTM tetap dilaporkan dengan k=48.

## Hasil utama
Sumber angka: `reports/results.json`, `reports/tables/clustering_metrics.csv`, `reports/tables/cluster_profiles.csv`, dan `artifacts/clusters/cluster_profiles.json`.

| Representasi | k | Silhouette tes | NMI tag alert | NMI alert, 3 seed (rata-rata ± SD) | ARI alert, 3 seed (rata-rata ± SD) |
|---|---:|---:|---:|---:|---:|
| Bag-of-events | 24 | 0,8294 | 0,0407 | 0,0326 ± 0,0001 | -0,0740 ± 0,0015 |
| TF-IDF+SVD | 24 | 0,8906 | 0,0364 | 0,0328 ± 0,0002 | -0,0771 ± 0,0002 |
| LSTM | 48 | 0,4486 | 0,1564 | 0,1247 ± 0,0100 | 0,0488 ± 0,0088 |
| GRU | 24 | 0,6135 | 0,1792 | 0,1572 ± 0,0032 | 0,0773 ± 0,0030 |

Semua baris di atas memakai data tes; 8,43% jendela tes ber-alert. OOV backoff menaikkan NMI tag LSTM dari 0,0959 ke 0,1564 dan GRU dari 0,0787 ke 0,1792; ARI alert kedua model berubah dari negatif menjadi positif. GRU memberi NMI tag tertinggi. Silhouette tinggi tidak otomatis berarti kelompok cocok dengan alert. Label acak memberi NMI tag paling tinggi hanya 0,0015. HDBSCAN pada embedding GRU menemukan 98 kelompok; 28,04% label tes menjadi noise dan 0,87% tidak mendapat proyeksi UMAP.

Contoh profil GRU (15 cluster aktif di data uji):
1. Cluster 16 berisi 3.320 jendela; 87,9% ber-alert, 2.514 bertag `APPSEV`, didominasi pesan login/error prefix `ciod`. F1 tag `APPSEV` 0,715.
2. Cluster 20 berisi 28.977 jendela (40,7% data uji); hanya 0,4% ber-alert dan 99,1% tokennya UNK, berisi dump penghitung setelah periode latih.
3. Cluster 5 berisi 11.809 jendela; 0,3% ber-alert, didominasi `iar <*> dear <*>` dan pesan kosong.
4. Cluster 17 berisi 7.514 jendela; 35,1% ber-alert, mencampur gagal muat image, debugger mati, dan kernel terminated (recall `KERNTERM` 0,996 tetapi precision 0,069).

## Yang harus bisa dijelaskan teman satu tim
1. Cluster seperti meja-meja untuk jendela log dengan sidik jari yang mirip; label alert tidak dipakai saat model dilatih.
2. Kami memilih k memakai validasi. Setelah OOV backoff, silhouette validasi GRU 0,7226 lebih tinggi daripada LSTM 0,7098 (selisih 0,0128 > toleransi 0,01), jadi GRU menjadi representasi utama.
3. Hasil label alert kini jauh lebih baik: NMI tag GRU 0,1792 (sebelumnya LSTM 0,0959) dan ARI alert GRU 0,0786 (sebelumnya negatif). Purity 95,10% tetap harus dibaca bersama baseline non-alert 91,57%.

## Pertanyaan dosen yang mungkin
- Mengapa representasi utama berubah dari LSTM ke GRU? → OOV backoff memperbaiki keduanya, tetapi silhouette validasi GRU naik lebih tinggi; aturan spesifikasi memilih silhouette tertinggi bila selisih >0,01.
- Mengapa NMI tag naik? → Token UNK yang nyaris tidak terlatih diganti template terdekat, sehingga embedding data uji tidak lagi didominasi vektor UNK yang hampir acak.
- Apakah proyeksi template membocorkan data uji? → Tidak; setiap template baru dipetakan sendiri dari teksnya ke template yang dikenal saat latih, tanpa label.
- Apakah kelompok bisa langsung memprediksi alert? → Belum bisa dipakai sebagai detektor; NMI 0,1792 jauh dari 1. Namun beberapa tag terpisah baik (F1 `APPSEV` 0,715), sementara `KERNTERM` punya recall 0,996 tetapi precision 0,069.

## Hal yang tidak berjalan sesuai rencana
Data lokal awalnya belum tersedia dan unduhan Zenodo terhalang DNS; setelah BGL.log diberikan, preprocessing lokal menyelesaikan prasyarat S06. Dari sampel peta 30.000 jendela, koordinat UMAP yang bisa digambar 29.976 titik; titik yang tidak terproyeksi dikeluarkan dari gambar.

## Koreksi dan Penamaan Cluster (S07)
- Cluster 20 adalah sisa noise terbesar: 99,1% tokennya UNK dan hanya 0,4% jendelanya ber-alert. Daftar "event utama" di profil tidak menghitung UNK, jadi nama cluster ini sengaja menyebut kebisingan/dump penghitung.
- Seluruh 24 centroid GRU kini memiliki nama deskriptif dan 6 keluarga semantik di `configs/cluster_names.yaml`, `artifacts/clusters/cluster_profiles.json`, `reports/tables/cluster_profiles.csv`, dan `reports/tables/cluster_names_all.csv`; 15 cluster aktif di data uji. Grafik bernama: `clu_cluster_sizes.png`, `clu_cluster_alert_rate.png`, `clu_confusion_tag_vs_cluster.png`, `clu_umap_clusters.png`.
- Katalog 48 centroid LSTM dari versi sebelumnya tidak lagi menjadi keluaran utama; angka LSTM k=48 tetap dilaporkan di tabel metrik.
