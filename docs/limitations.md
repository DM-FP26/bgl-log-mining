# Keterbatasan

Angka bersumber dari `reports/results.json` dan `reports/tables/`.

## Data dan pembagian
- **Concept drift berat.** 60,5% token data tes adalah UNK (validasi 2,2%). Hasil tes "semua jendela" banyak mencerminkan jenis pesan baru. Bagian tanpa UNK hanya 25.356 jendela (1.056 ber-alert).
- **Drain3 dilatih pada seluruh aliran log** (tanpa label), jadi pembentukan template ikut melihat periode tes. Kosakata model hanya dari data latih.
- **Pembagian kronologis dengan alert yang menggerombol (bursty):** rasio alert tiap split berbeda.
- **Label adalah tag dari sistem era 2005** dan belum tentu mencerminkan perangkat keras modern.
- **Jendela mencampur banyak node** dalam satu aliran waktu.
- **Hanya satu dataset** (BGL).

## Model
- Akurasi top-1 tinggi terutama karena event berulang: "ulang event terakhir" sudah 0,958. Pada semua jendela tes, bigram (0,963) lebih tinggi daripada LSTM dan GRU.
- **Loss model bukan detektor anomali:** AUROC tes tanpa UNK 0,464 (LSTM) dan 0,446 (GRU).
- Tidak ada pencarian hyperparameter berskala besar; setiap model dilatih dengan satu seed.
- Embedding tidak dijamin sama setelah dilatih ulang.

## Clustering
- Kesesuaian dengan tag alert lemah (NMI 0,096 untuk LSTM, nilai satu seed). ARI negatif di tes.
- Satu cluster besar (43.870 jendela, 96,8% token UNK) menampung sebagian besar alert; hanya satu cluster yang mayoritas alert.
- Jumlah klaster berbeda antar representasi (24, 24, 48, 32), dan k LSTM sama dengan nilai terbesar yang dicoba, jadi perbandingan NMI tidak sepenuhnya setara.
- Silhouette tinggi tidak berarti cluster bermakna bagi alert.
- Uji ukuran jendela memakai subsampel dan model LSTM yang dilatih pada ukuran 20.

## Penambangan pola
- Cakupan (recall) rendah: aturan hanya berlaku untuk sebagian kecil jendela pra-alert.
- Data pra-alert dan kontrol dibuat seimbang, jadi lift maksimum 2 dan confidence tidak sama dengan peluang di dunia nyata.
- Pada periode akhir yang tidak dipakai untuk menambang, median lift 20 aturan teratas turun menjadi 1,77 dan hanya 60% memenuhi ambang lift.
- Pola adalah asosiasi, bukan sebab-akibat, dan tidak membuktikan sistem bisa memprediksi kegagalan.

## Saran pengembangan
1. Tangani UNK: perbarui template dan kosakata secara berkala, atau representasikan pesan baru lewat teksnya.
2. Bentuk jendela per node dan bandingkan dengan aliran gabungan.
3. Uji pada dataset log kedua dengan beberapa seed pelatihan.
