# Klasifikasi Alert Superkomputer dari Log Sistem (BGL)

Memprediksi alert dari 4,7 juta baris log BlueGene/L (LLNL). Fokus rebuild ini
bukan satu skor tinggi, melainkan **rantai keputusan yang bisa diaudit**:
setiap parameter punya artefak EDA di belakangnya, ambang keberhasilan
ditulis sebelum eksperimen jalan, dan test dinilai tepat satu kali.
Hasilnya tiga *negative results* jujur - dan itu justru produk utamanya.

Bahasa: **id** | [English](docs/en/README.md)

```mermaid
flowchart TD
  RAW["Log mentah<br/>4.747.963 baris"] --> E0["E0 · verifikasi<br/>cocok angka publikasi: 0,0000%"]
  E0 --> E1["E1 · EDA, 10 analisis<br/>hening 96,5% · node gemuk 43,7%<br/>drift: UNK test 68,45% · pra-alert sirkular 99,72%"]
  E1 --> E2["E2 · kunci keputusan<br/>15 baris · frozen 2026-12-09<br/>ambang pra-registrasi"]
  E2 --> E3["E3 · jendela tetap<br/>158.263 x 30 event · kosakata 921 + UNK"]
  E3 --> TR["train<br/>110.693 jendela"]
  E3 --> VA["validasi<br/>24.083 jendela"]
  E3 --> TE["test<br/>23.487 · sekali · terkunci"]

  subgraph E4["E4 · top-1 event berikutnya (validasi)"]
    direction LR
    M["majority<br/>0,0000"]:::cand
    R["repeat-last<br/>0,8680"]:::cand
    B["bigram<br/>0,8877"]:::win
    G["GRU<br/>0,8961 · +0,84 vs bar +2,0"]:::fail
  end
  TR --> E4
  VA --> E4

  subgraph E5["E5 · clustering (k 2..20, silhouette validasi)"]
    direction LR
    T["TF-IDF+SVD(64)<br/>k=17 · sil 0,6413"]:::cand
    GE["embedding GRU<br/>k=15 · sil 0,7562"]:::win
    X["test sekali<br/>NMI 0,034 / 0,073<br/>ambang 0,05 / 0,10"]:::fail
    GE --> X
  end
  TR --> E5
  VA --> E5
  G -.->|embedding| GE
  TE -.-> X

  E4 --> E7["E7 · results.json v3<br/>laporan dwibahasa"]:::final
  X --> E7
  E7 -.-> AN["Lampiran A/B/C + D/E · eksploratif, tanpa refit<br/>A: peringkat stabil · B: badai bukan penopang<br/>C: masking menolong · D: split acak membuktikan drift<br/>E: dua peta klaster dinamai"]:::cand
  E7 --> FIN["Hasil akhir: negatif yang jujur<br/>· bigram terkuat, GRU gagal ambang +2,0<br/>· klaster tidak selaras label - drift terbukti (lampiran D)<br/>· protokolnya yang produk: pra-registrasi, test sekali"]:::final

  classDef fail stroke:#e5484d,stroke-width:2px
  classDef win stroke:#30a46c,stroke-width:2px
  classDef cand stroke:#f5a623,stroke-width:2px
  classDef final stroke:#0ea5e9,stroke-width:2px
```

Kotak hijau = terpilih/terkuat, oranye = kandidat/baseline, merah = gagal ambang
yang didaftarkan. Panah putus-putus = jalur yang tidak mengubah konfigurasi.

## Hasil singkat

- Model terkuat di validasi: **bigram, top-1 0,8877** - baseline murah menang
- GRU vs bigram: **+0,84 poin** melawan ambang pra-registrasi **+2,0** → gagal
- Klaster vs label (test): NMI biner **0,034**, NMI 41 tag **0,073** melawan
  ambang 0,05 / 0,10 → gagal
- Test dievaluasi **1 kali** (2026-12-13), dikunci di `e5_test_lock.json`
- Penjelasan negatifnya nyata: **drift kosakata** - NMI tag 0,4826 di validasi
  runtuh ke 0,0731 di test karena 68,45% event test memakai template yang
  tidak pernah dilihat train. Kontrol split acak (lampiran D, memo 2026-12-14)
  membuktikannya: di data pra-test, UNK turun ke 0,21% dan NMI tag melonjak
  ke 0,73 - representasinya tidak rusak, masa depannya yang rusak

## Yang diuji

Semua varian memakai split kronologis 70/15/15 yang sama, seed 42, dan
kosakata yang dibangun dari train saja. Test tidak dipakai memilih apa pun.

| Tahap | Varian | Validasi | Test | Vonis |
|---|---|---:|---:|---|
| E4 | majority_next | 0,0000 | - | baseline |
| E4 | repeat_last | 0,8680 | - | baseline kuat |
| E4 | bigram | **0,8877** | - | **terkuat** |
| E4 | GRU (epoch 7/15) | 0,8961 | - | +0,84 vs bar +2,0 → **gagal** |
| E5 | TF-IDF+SVD(64), k=17 | silhouette 0,6413 | tidak dinilai (bukan terpilih) | kandidat |
| E5 | embedding GRU, k=15 | silhouette 0,7562 | NMI 0,034 / 0,073 | terpilih → **gagal ambang** |

## Kenapa hasil negatif ini bisa dipercaya

1. **Pra-registrasi dulu, jalan kemudian.** Ambang (+2,0 poin; NMI 0,05/0,10)
   ditulis di log keputusan dan dibekukan 2026-12-09, sebelum test disentuh.
2. **Test satu kali.** Gemboknya ada di `reports/tables/e5_test_lock.json`;
   bahkan skenario lampiran dijalankan hanya di validasi.
3. **Negatif dilaporkan sebagai negatif.** Kenaikan GRU +10,3 poin pada
   posisi berubah dicatat sebagai temuan sekunder, bukan diselundupkan
   sebagai klaim utama.
4. **Lampiran mengonfirmasi keputusan beku, bukan mengubahnya.** Peringkat
   baseline stabil di jendela 20/30/60; masking terbukti menolong (pesan
   persis menaikkan UNK validasi 19% → 71% dan menghapus keselarasan label
   klaster); node badai tidak terbukti menjadi penopang clustering di
   validasi. Tidak satu pun angka lampiran mengubah konfigurasi laporan.

## Menjalankan

```bash
git clone https://github.com/DM-FP26/bgl-log-mining.git
cd bgl-log-mining && git checkout eda-driven
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# letakkan BGL.log di data/raw/ (sumber: Loghub, lihat data/raw/README.md)
python scripts/e0_setup.py          # verifikasi dataset
python scripts/e1_eda.py all        # 10 analisis EDA
python scripts/e3_preprocess.py     # parser, masker, jendela, split
python scripts/e4_baselines.py      # baseline + TF-IDF/SVD
python scripts/e4_train_gru.py --device cuda --epochs 15
python scripts/e5_cluster.py        # clustering + gembok test
python scripts/e5_sensitivity.py
python scripts/e7_annex_scenarios.py  # lampiran A/B/C (eksploratif)
python scripts/e7_annex_d_random_split.py  # annex D (memo 2026-12-14)
python scripts/e7_annex_e_cluster_naming.py  # annex E (memo 2026-12-15)
python scripts/e7_results.py        # rakit reports/results.json
python -m pytest tests/ -q
```

Tur terpandu bukti E1: `notebooks/e1_eda_tour.ipynb`.

## Dokumentasi

- Laporan: [`docs/report.md`](docs/report.md) (id) /
  [`docs/en/report.md`](docs/en/report.md) (en)
- Sumber tunggal angka: [`reports/results.json`](reports/results.json)
- Log keputusan + pra-registrasi: [`docs/decisions/DECISION-LOG.md`](docs/decisions/DECISION-LOG.md)
- Spesifikasi: [`docs/V2-SPEC.md`](docs/V2-SPEC.md); catatan per tahap: `docs/notes/`

## Batasan

- 68,45% event test memakai template yang tidak ada di train; tanpa
  tampilan tanpa-UNK, angka akan terlihat lebih baik dari kenyataan.
- Satu node menyumbang 43,7% seluruh alert - lalu lintas alert tidak
  independen, dan klaim apa pun harus menyebut ini.
- Silhouette tidak sebanding antar-ruang fitur, dan pemilihan k tidak
  memberi sanksi cluster kosong (6 dari 15 kosong di test).

## Tim dan kredit

Muhamad Nafi' Mulyo, Bima Satriawan, Ahmad Zaki Fauzan Nabil,
Muhammad Nazwar Fakhrurrozy, Rayyan Binar Ramadhan.
Kelompok 1, Pembelajaran Mesin.

Dataset: log BlueGene/Supercloud, Lawrence Livermore National Labs, via
[Loghub](https://github.com/logpai/loghub) (proyek:
[USENIX CFDR](https://www.usenix.org/cfdr-data#hpc4)). Sitasi: Oliner &
Stearley, *What Supercomputers Say* (DSN 2007); Zhu et al., *Loghub*
(ISSRE 2023, [arXiv:2008.06448](https://arxiv.org/abs/2008.06448)).
