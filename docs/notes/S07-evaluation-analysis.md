# S07. Evaluasi dan analisis hasil

## Apa yang dilakukan
Semua hasil dikumpulkan ke `reports/results.json` dan diringkas di `reports/tables/final_summary.csv`. Kami juga menguji apakah "kebingungan" model (loss, yaitu seberapa kaget model saat melihat event berikutnya) bisa menandai jendela ber-alert, memeriksa cluster yang berhasil dan gagal, serta mengulang K-Means dengan ukuran jendela 10, 20, dan 40.

## Kenapa dilakukan begitu
Pilihan model hanya memakai data validasi (loss validasi LSTM 0,371 < GRU 0,411, jadi **LSTM** dipakai di aplikasi). Data tes hanya untuk melaporkan. Uji ukuran jendela memakai sebagian data dan model LSTM lama (kosakata sama) supaya murah.

## Hasil utama (tiga temuan terpenting)
1. **Model sekuens hanya sedikit berbeda dari tebakan sederhana.** Top-1 semua jendela tes: LSTM 0,958; GRU 0,960; bigram 0,963; "ulang event terakhir" 0,958. Tanpa UNK: 0,960; 0,960; 0,954; 0,943. Keunggulan jelas hanya saat event berubah (tanpa UNK: LSTM 0,450 vs bigram 0,301).
2. **Loss model tidak mendeteksi alert.** AUROC LSTM tes 0,583, tetapi porsi UNK saja memberi 0,591. Tanpa UNK AUROC turun ke 0,464 (0,5 = tebak acak); di validasi 0,475. Alert di BGL sering berupa pesan berulang, sehingga mudah ditebak (dugaan kami).
3. **Cluster hanya menangkap sebagian kecil alert.** Hanya 1 cluster tes mayoritas alert (cluster 38), memuat 518 dari 6.005 jendela ber-alert. Cluster 34 menampung 43.870 jendela, 96,8% tokennya UNK.

## Analisis kesalahan
- Tag terpisah paling baik: `KERNTERM` (recall 0,985; precision 0,988 di cluster 38). Buruk di antara tag besar: `KERNMC` (F1 0,031), `APPRES` (0,014), `APPTO` (0,009) (`eval_tag_separation.csv`). Recall `APPTO` 1,0 itu semu: semuanya masuk cluster besar yang isinya campur.
- Cluster paling campur (`eval_mixed_clusters.csv`): 20 (25,9% alert; `ciod: LOGIN <*> failed`), 24 (12,3%; `ciod: Error loading <*> invalid or missing program image`), 34 (11,1%; `<UNK>`).
- Benar: jendela 410144 → cluster 38, `rts: kernel terminated for reason <NUM>` (alert KERNTERM). Jendela 403579 → cluster 30, `iar <*> dear <*>` (normal). Jendela 403782 → cluster 17, pesan kosong dan `iar <*> dear <*>` (normal). Hanya contoh pertama yang menyangkut alert.
- Salah: jendela 404338 (alert KERNMC, `CE sym <NUM>...`) → cluster 43 yang hanya 3,8% alert. Jendela 421598 (alert APPSEV, 20x `<UNK>`) → cluster 34.
- Validasi (2 Sep–4 Nov 2005) vs tes (4 Nov 2005–4 Jan 2006): rasio alert 6,5% vs 8,4%; token UNK 2,2% vs 60,5%; NMI tag 0,141 vs 0,096. Silhouette tes lebih tinggi (0,847 vs 0,669), kemungkinan karena banyak jendela UNK identik, bukan karena cluster lebih bermakna.
- Ukuran jendela (`eval_window_size_sensitivity.csv`, NMI tag tes, rata-rata 3 seed): LSTM 0,073 / 0,077 / 0,063 untuk ukuran 10 / 20 / 40; bag-of-events 0,038 / 0,039 / 0,037. LSTM tetap lebih tinggi, tetapi simpangannya besar (0,021–0,025).

## Yang harus bisa dijelaskan teman satu tim
1. Akurasi tinggi bisa menipu: mengulang event terakhir saja sudah 95,8% (seperti menebak "besok cuacanya sama dengan hari ini").
2. Concept drift: jenis pesan baru muncul setelah periode latih, sehingga model melihatnya sebagai "tidak dikenal" (UNK).
3. Satu keterbatasan yang wajib disebut: sistem ini **tidak** memprediksi kegagalan.

## Satu kalimat kesimpulan jujur
Embedding LSTM berasosiasi lebih baik dengan tag alert daripada hitungan event biasa, tetapi asosiasinya lemah dan tidak cukup untuk deteksi alert.

## Pertanyaan dosen yang mungkin
- Kenapa AUROC di bawah 0,5? → Jendela alert tanpa UNK justru sedikit lebih mudah ditebak model daripada jendela normal.
- Apakah NMI 0,096 bagus? → Tidak; hanya jauh di atas label acak (0,0019).

## Hal yang tidak berjalan sesuai rencana
Spesifikasi meminta tiga contoh "benar"; hanya satu cluster mayoritas alert, jadi dua contoh benar lainnya adalah jendela normal. Embedding dibuat ulang di CPU karena tidak disimpan di git.
