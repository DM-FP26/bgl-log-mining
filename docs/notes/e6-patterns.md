# E6 - Pattern mining (dilewati)

Status: **dilewati berdasarkan keputusan E2**, bukan kegagalan eksperimental.
Tanggal: 2026-12-14
Branch: `eda-driven`

## Apa yang seharusnya dikerjakan

Mencari rantai event yang sering muncul tepat sebelum alert, dengan kontrol
sepadan waktu, lalu melaporkan support, confidence, lift, recall, dan
kestabilan pada hold-out temporal.

## Kenapa dilewati

| pemeriksaan E1 | angka | akibat |
|---|---|---|
| `e1_09_prealert_overlap.csv` | 99,72% alert punya alert lain dalam 60 detik sebelumnya (rata-rata 658) | jendela pra-alert hampir selalu sirkular |
| `e1_04_burstiness.csv` | hanya 968 alert pembuka badai (gap 60 s) | populasi target terlalu kecil |
| `e1_05_alert_nodes_top20.csv` | satu node menyumbang 43,7% alert | "pola" yang muncul hanya badai itu sendiri |
| `e1_10_pattern_viability.csv` | lift pasangan tertinggi 231 tapi hanya di 66 menit | support tidak cukup untuk klaim umum |

Syarat E6 di spesifikasi: lanjut hanya kalau uji viabilitas E1 lolos. Uji itu
tidak lolos, jadi jalur ini ditutup sebelum ada satu pun angka test dipakai.

## Yang dikorbankan

Pertanyaan "pola apa yang mendahului alert" tidak dijawab. Laporan harus
menyebut ini sebagai batasan, bukan menghilangkannya.

## Kalau mau dibuka lagi

Butuh memo bertanggal di `docs/decisions/DECISION-LOG.md` dengan bukti baru,
bukan suntingan pada baris 15. Kondisi paling masuk akal: segmentasi badai
yang lebih baik, atau data tambahan di luar jendela Nov-Jan.

## Bukti

- `reports/tables/e1_04_burstiness.csv`
- `reports/tables/e1_09_prealert_overlap.csv`
- `reports/tables/e1_10_pattern_viability.csv`
- `docs/decisions/DECISION-LOG.md` baris 15
