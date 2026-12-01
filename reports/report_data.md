# Daftar angka laporan

Dibuat oleh `scripts/s09_build_report_data.py` dari `reports/results.json`, tabel di `reports/tables/`, dan berkas konfigurasi.

| Nama | Nilai | Arti / sumber |
|---|---|---|
| n_lines | 4.747.963 | baris log (results.json dataset) |
| n_alert_lines | 348.460 | baris alert (results.json dataset) |
| n_templates | 396 | template (results.json dataset) |
| n_windows | 474.795 | jendela (results.json dataset) |
| n_windows_with_alert | 40.514 | jendela ber-alert (results.json dataset) |
| window_size | 20 | ukuran jendela (results.json dataset) |
| window_step | 10 | langkah jendela (results.json dataset) |
| n_distinct_nodes | 69.252 | node berbeda (results.json dataset) |
| n_distinct_components | 15 | komponen berbeda (results.json dataset) |
| n_distinct_levels | 10 | level berbeda (results.json dataset) |
| n_distinct_alert_tags | 41 | tag alert berbeda (results.json dataset) |
| fatal_level_lines | 855.501 | baris level FATAL (results.json dataset) |
| fatal_level_not_alert | 507.103 | baris FATAL bukan alert (results.json dataset) |
| alert_ratio | 7,34% | porsi baris alert |
| fatal_not_alert_ratio | 59,3% | FATAL bukan alert |
| median_chars | 26 | median panjang pesan (karakter) |
| max_chars | 838 | panjang pesan maksimum |
| date_first | 2005-06-03 | tanggal pertama (UTC) |
| date_last | 2006-01-04 | tanggal terakhir (UTC) |
| n_bursts | 820 | gerombolan alert |
| burst_median | 6 | median ukuran gerombolan |
| burst_max | 152.183 | gerombolan terbesar |
| burst_share10 | 99,6% | alert dalam gerombolan >= 10 baris |
| empty_content | 34.470 | audit data kotor: empty_content |
| non_ascii_lines | 8 | audit data kotor: non_ascii_lines |
| duplicate_lines | 4 | audit data kotor: duplicate_lines |
| node_is_dash_null_or_unknown | 116.659 | audit data kotor: node_is_dash_NULL_or_UNKNOWN |
| missing_node_repeat_field | 324 | audit data kotor: missing_node_repeat_field |
| n_time_gaps_over_1h | 1.005 | audit data kotor: n_time_gaps_over_1h |
| malformed_lines | 0 | audit data kotor: malformed_lines |
| alert_tags_with_fewer_than_100_lines | 20 | audit data kotor: alert_tags_with_fewer_than_100_lines |
| timestamps_out_of_order | 0 | audit data kotor: timestamps_out_of_order |
| n_unique_messages | 358.360 | pra-pemrosesan: n_unique_messages |
| templates_covering_99pct_lines | 102 | pra-pemrosesan: templates_covering_99pct_lines |
| singleton_templates | 21 | pra-pemrosesan: singleton_templates |
| vocab_size_incl_pad_unk | 241 | pra-pemrosesan: vocab_size_incl_pad_unk |
| lines_changed_by_cleaning | 34.474 | pra-pemrosesan: lines_changed_by_cleaning |
| gap_windows | 2 | pra-pemrosesan: gap_windows |
| n_train | 332.356 | jendela train |
| alert_train | 9,00% | jendela ber-alert train |
| unk_train | 0,002% | token UNK train |
| unkfree_train | 332.282 | jendela train tanpa UNK |
| unkfree_alert_train | 29.867 | jendela alert train tanpa UNK |
| date_train_first | 2005-06-03 | awal train |
| date_train_last | 2005-09-02 | akhir train |
| n_val | 71.219 | jendela val |
| alert_val | 6,47% | jendela ber-alert val |
| unk_val | 2,2% | token UNK val |
| unkfree_val | 69.359 | jendela val tanpa UNK |
| unkfree_alert_val | 4.467 | jendela alert val tanpa UNK |
| date_val_first | 2005-09-02 | awal val |
| date_val_last | 2005-11-04 | akhir val |
| n_test | 71.216 | jendela test |
| alert_test | 8,43% | jendela ber-alert test |
| unk_test | 60,5% | token UNK test |
| unkfree_test | 25.356 | jendela test tanpa UNK |
| unkfree_alert_test | 1.056 | jendela alert test tanpa UNK |
| date_test_first | 2005-11-04 | awal test |
| date_test_last | 2006-01-04 | akhir test |
| split_train | 70% | porsi split train |
| split_val | 15% | porsi split val |
| split_test | 15% | porsi split test |
| lstm_params | 277.937 | parameter lstm |
| lstm_epochs | 12 | epoch lstm |
| lstm_best_epoch | 9 | epoch terbaik lstm |
| lstm_seconds | 98,2 | detik pelatihan lstm |
| lstm_val_loss | 0,371 | loss validasi lstm |
| lstm_val_top1 | 91,6% | top-1 validasi lstm |
| lstm_test_top1 | 95,8% | lstm test top1 |
| lstm_test_top5 | 97,6% | lstm test top5 |
| lstm_test_top1_on_changes | 31,7% | lstm test top1_on_changes |
| lstm_test_loss | 0,595 | lstm test loss |
| lstm_test_perplexity | 1,813 | lstm test perplexity |
| lstm_test_unk_free_top1 | 96,0% | lstm test_unk_free top1 |
| lstm_test_unk_free_top5 | 99,2% | lstm test_unk_free top5 |
| lstm_test_unk_free_top1_on_changes | 45,0% | lstm test_unk_free top1_on_changes |
| lstm_test_unk_free_loss | 0,175 | lstm test_unk_free loss |
| lstm_test_unk_free_perplexity | 1,192 | lstm test_unk_free perplexity |
| gru_params | 220.081 | parameter gru |
| gru_epochs | 10 | epoch gru |
| gru_best_epoch | 7 | epoch terbaik gru |
| gru_seconds | 54,0 | detik pelatihan gru |
| gru_val_loss | 0,411 | loss validasi gru |
| gru_val_top1 | 91,5% | top-1 validasi gru |
| gru_test_top1 | 96,0% | gru test top1 |
| gru_test_top5 | 97,7% | gru test top5 |
| gru_test_top1_on_changes | 32,7% | gru test top1_on_changes |
| gru_test_loss | 0,712 | gru test loss |
| gru_test_perplexity | 2,037 | gru test perplexity |
| gru_test_unk_free_top1 | 96,0% | gru test_unk_free top1 |
| gru_test_unk_free_top5 | 99,3% | gru test_unk_free top5 |
| gru_test_unk_free_top1_on_changes | 46,3% | gru test_unk_free top1_on_changes |
| gru_test_unk_free_loss | 0,182 | gru test_unk_free loss |
| gru_test_unk_free_perplexity | 1,200 | gru test_unk_free perplexity |
| bigram_test_top1 | 96,3% | baseline bigram test_all top1 |
| bigram_test_top1_on_changes | 18,7% | baseline bigram test_all top1_on_changes |
| repeat_last_test_top1 | 95,8% | baseline repeat_last test_all top1 |
| repeat_last_test_top1_on_changes | 0,0% | baseline repeat_last test_all top1_on_changes |
| most_frequent_test_top1 | 0,0% | baseline most_frequent test_all top1 |
| most_frequent_test_top1_on_changes | 0,0% | baseline most_frequent test_all top1_on_changes |
| bigram_test_unk_free_top1 | 95,4% | baseline bigram test_unk_free top1 |
| bigram_test_unk_free_top1_on_changes | 30,1% | baseline bigram test_unk_free top1_on_changes |
| repeat_last_test_unk_free_top1 | 94,3% | baseline repeat_last test_unk_free top1 |
| repeat_last_test_unk_free_top1_on_changes | 0,0% | baseline repeat_last test_unk_free top1_on_changes |
| most_frequent_test_unk_free_top1 | 0,0% | baseline most_frequent test_unk_free top1 |
| most_frequent_test_unk_free_top1_on_changes | 0,0% | baseline most_frequent test_unk_free top1_on_changes |
| bigram_val_top1 | 90,2% | baseline bigram val_all top1 |
| bigram_val_top1_on_changes | 24,7% | baseline bigram val_all top1_on_changes |
| repeat_last_val_top1 | 88,6% | baseline repeat_last val_all top1 |
| repeat_last_val_top1_on_changes | 0,0% | baseline repeat_last val_all top1_on_changes |
| most_frequent_val_top1 | 0,0% | baseline most_frequent val_all top1 |
| most_frequent_val_top1_on_changes | 0,0% | baseline most_frequent val_all top1_on_changes |
| n_prealert_windows | 606 | pola: n_prealert_windows |
| n_control_windows | 606 | pola: n_control_windows |
| n_itemsets | 196 | pola: n_itemsets |
| n_rules | 83 | pola: n_rules |
| n_sequential_patterns | 293 | pola: n_sequential_patterns |
| items_used | 150 | pola: items_used |
| dropped_prealert | 214 | jendela pra-alert dibuang |
| pat_min_support | 0,02 | ambang pola min_support |
| pat_min_confidence | 0,60 | ambang pola min_confidence |
| pat_min_lift | 1,20 | ambang pola min_lift |
| pat_max_len | 4 | ambang pola max_len |
| stab_top20 | 16 | aturan stabil di 20 teratas |
| stab_found | 20 | aturan ditemukan kembali |
| hold_lift | 1,77 | median lift periode akhir |
| hold_share | 60% | aturan lolos periode akhir |
| matched_lift | 2,00 | median lift kontrol sepadan waktu |
| share_error_rules | 10% | aturan teratas memuat level error |
| top_pre_tag | KERNMC | tag terbanyak setelah jendela pra-alert |
| top_pre_tag_n | 247 | jumlahnya |
| rule1_text | MidplaneSwitchController performing bit sparing on <NODE> bit <NUM> \| total of <NUM> ddr error(s) detected and corrected | aturan teratas |
| rule1_support | 4,2% | support aturan teratas (seluruh jendela) |
| rule1_pre_share | 8,4% | porsi jendela pra-alert yang tercakup |
| rule1_conf | 100% | confidence aturan teratas |
| rule1_lift | 2,0 | lift aturan teratas |
| seq1_pre | 11,4% | support pra-alert pola berurutan teratas |
| seq1_ctrl | 0,0% | support kontrol pola berurutan teratas |
| bow_k | 24 | k bow |
| bow_silhouette | 0,829 | silhouette uji bow |
| bow_davies_bouldin | 0,850 | davies_bouldin uji bow |
| bow_ch | 2.408 | Calinski-Harabasz uji bow |
| bow_nmi | 0,041 | NMI tag uji bow (seed 42) |
| bow_ari | -0,078 | ARI tag uji bow |
| bow_purity | 91,6% | purity uji bow |
| bow_seed_nmi | 0,033 ± 0,000 | NMI alert biner 3 seed bow |
| bow_seed_ari | -0,074 ± 0,001 | ARI alert biner 3 seed bow |
| bow_val_sil | 0,696 | silhouette validasi bow |
| bow_val_nmi | 0,090 | NMI tag validasi bow |
| tfidf_svd_k | 24 | k tfidf_svd |
| tfidf_svd_silhouette | 0,891 | silhouette uji tfidf_svd |
| tfidf_svd_davies_bouldin | 0,453 | davies_bouldin uji tfidf_svd |
| tfidf_svd_ch | 5.766 | Calinski-Harabasz uji tfidf_svd |
| tfidf_svd_nmi | 0,036 | NMI tag uji tfidf_svd (seed 42) |
| tfidf_svd_ari | -0,083 | ARI tag uji tfidf_svd |
| tfidf_svd_purity | 91,6% | purity uji tfidf_svd |
| tfidf_svd_seed_nmi | 0,033 ± 0,000 | NMI alert biner 3 seed tfidf_svd |
| tfidf_svd_seed_ari | -0,077 ± 0,000 | ARI alert biner 3 seed tfidf_svd |
| tfidf_svd_val_sil | 0,732 | silhouette validasi tfidf_svd |
| tfidf_svd_val_nmi | 0,090 | NMI tag validasi tfidf_svd |
| lstm_k | 48 | k lstm |
| lstm_silhouette | 0,847 | silhouette uji lstm |
| lstm_davies_bouldin | 1,001 | davies_bouldin uji lstm |
| lstm_ch | 5.163 | Calinski-Harabasz uji lstm |
| lstm_nmi | 0,096 | NMI tag uji lstm (seed 42) |
| lstm_ari | -0,046 | ARI tag uji lstm |
| lstm_purity | 92,3% | purity uji lstm |
| lstm_seed_nmi | 0,048 ± 0,008 | NMI alert biner 3 seed lstm |
| lstm_seed_ari | -0,057 ± 0,017 | ARI alert biner 3 seed lstm |
| lstm_val_sil | 0,669 | silhouette validasi lstm |
| lstm_val_nmi | 0,141 | NMI tag validasi lstm |
| gru_k | 32 | k gru |
| gru_silhouette | 0,810 | silhouette uji gru |
| gru_davies_bouldin | 1,165 | davies_bouldin uji gru |
| gru_ch | 4.263 | Calinski-Harabasz uji gru |
| gru_nmi | 0,079 | NMI tag uji gru (seed 42) |
| gru_ari | -0,034 | ARI tag uji gru |
| gru_purity | 91,6% | purity uji gru |
| gru_seed_nmi | 0,046 ± 0,011 | NMI alert biner 3 seed gru |
| gru_seed_ari | -0,034 ± 0,002 | ARI alert biner 3 seed gru |
| gru_val_sil | 0,673 | silhouette validasi gru |
| gru_val_nmi | 0,129 | NMI tag validasi gru |
| k_max | 48 | k terbesar yang dicoba |
| hdb_k | 113 | klaster HDBSCAN |
| hdb_noise | 21,46% | noise HDBSCAN |
| hdb_nmi | 0,035 | NMI tag HDBSCAN |
| hdb_silhouette | 0,679 | silhouette HDBSCAN |
| shuffled_nmi_max | 0,0019 | NMI tag tertinggi dengan label diacak |
| majority_purity | 91,6% | purity satu klaster |
| auroc_lstm_val_all | 0,475 | AUROC skor anomali |
| ap_lstm_val_all | 0,089 | average precision |
| base_val_all | 0,065 | rasio dasar alert |
| auroc_gru_val_all | 0,414 | AUROC skor anomali |
| ap_gru_val_all | 0,074 | average precision |
| auroc_unk_share_only_val_all | 0,502 | AUROC skor anomali |
| ap_unk_share_only_val_all | 0,065 | average precision |
| auroc_lstm_val_unk_free | 0,472 | AUROC skor anomali |
| ap_lstm_val_unk_free | 0,090 | average precision |
| base_val_unk_free | 0,064 | rasio dasar alert |
| auroc_gru_val_unk_free | 0,407 | AUROC skor anomali |
| ap_gru_val_unk_free | 0,074 | average precision |
| auroc_lstm_test_all | 0,583 | AUROC skor anomali |
| ap_lstm_test_all | 0,102 | average precision |
| base_test_all | 0,084 | rasio dasar alert |
| auroc_gru_test_all | 0,587 | AUROC skor anomali |
| ap_gru_test_all | 0,105 | average precision |
| auroc_unk_share_only_test_all | 0,591 | AUROC skor anomali |
| ap_unk_share_only_test_all | 0,101 | average precision |
| auroc_lstm_test_unk_free | 0,464 | AUROC skor anomali |
| ap_lstm_test_unk_free | 0,046 | average precision |
| base_test_unk_free | 0,042 | rasio dasar alert |
| auroc_gru_test_unk_free | 0,446 | AUROC skor anomali |
| ap_gru_test_unk_free | 0,045 | average precision |
| cov_alert_windows | 6.005 | cakupan alert: alert_windows |
| cov_alert_windows_in_mostly_alert_clusters | 518 | cakupan alert: alert_windows_in_mostly_alert_clusters |
| cov_normal_windows_in_mostly_alert_clusters | 0 | cakupan alert: normal_windows_in_mostly_alert_clusters |
| cov_alert_windows_in_below_base_rate_clusters | 129 | cakupan alert: alert_windows_in_below_base_rate_clusters |
| cov_n_clusters_used | 23 | cakupan alert: n_clusters_used |
| cov_n_mostly_alert_clusters | 1 | cakupan alert: n_mostly_alert_clusters |
| cov_share | 8,6% | alert uji yang masuk klaster mayoritas alert |
| sens_bow_10 | 0,038 ± 0,001 | sensitivitas ukuran jendela, NMI tag uji |
| sens_tfidf_svd_10 | 0,038 ± 0,000 | sensitivitas ukuran jendela, NMI tag uji |
| sens_lstm_10 | 0,073 ± 0,022 | sensitivitas ukuran jendela, NMI tag uji |
| sens_bow_20 | 0,039 ± 0,003 | sensitivitas ukuran jendela, NMI tag uji |
| sens_tfidf_svd_20 | 0,037 ± 0,000 | sensitivitas ukuran jendela, NMI tag uji |
| sens_lstm_20 | 0,077 ± 0,021 | sensitivitas ukuran jendela, NMI tag uji |
| sens_bow_40 | 0,037 ± 0,000 | sensitivitas ukuran jendela, NMI tag uji |
| sens_tfidf_svd_40 | 0,042 ± 0,006 | sensitivitas ukuran jendela, NMI tag uji |
| sens_lstm_40 | 0,063 ± 0,025 | sensitivitas ukuran jendela, NMI tag uji |
| tag_kernterm_recall | 0,985 | recall tag KERNTERM |
| tag_kernterm_precision | 0,988 | precision tag KERNTERM |
| tag_kernterm_f1 | 0,987 | f1 tag KERNTERM |
| tag_kernterm_n | 520 | jendela uji tag KERNTERM |
| tag_kernmc_recall | 0,041 | recall tag KERNMC |
| tag_kernmc_precision | 0,025 | precision tag KERNMC |
| tag_kernmc_f1 | 0,031 | f1 tag KERNMC |
| tag_kernmc_n | 148 | jendela uji tag KERNMC |
| tag_appsev_recall | 0,953 | recall tag APPSEV |
| tag_appsev_precision | 0,081 | precision tag APPSEV |
| tag_appsev_f1 | 0,148 | f1 tag APPSEV |
| tag_appsev_n | 3.708 | jendela uji tag APPSEV |
| tag_appres_recall | 0,997 | recall tag APPRES |
| tag_appres_precision | 0,007 | precision tag APPRES |
| tag_appres_f1 | 0,014 | f1 tag APPRES |
| tag_appres_n | 317 | jendela uji tag APPRES |
| tag_appto_recall | 1,000 | recall tag APPTO |
| tag_appto_precision | 0,005 | precision tag APPTO |
| tag_appto_f1 | 0,009 | f1 tag APPTO |
| tag_appto_n | 202 | jendela uji tag APPTO |
| c20_size | 545 | ukuran klaster 20 |
| c20_alert | 25,9% | rasio alert klaster 20 |
| c20_unk | 0,5% | porsi UNK klaster 20 |
| c24_size | 2.826 | ukuran klaster 24 |
| c24_alert | 12,3% | rasio alert klaster 24 |
| c24_unk | 2,1% | porsi UNK klaster 24 |
| c30_size | 9.307 | ukuran klaster 30 |
| c30_alert | 0,0% | rasio alert klaster 30 |
| c30_unk | 0,0% | porsi UNK klaster 30 |
| c34_size | 43.870 | ukuran klaster 34 |
| c34_alert | 11,1% | rasio alert klaster 34 |
| c34_unk | 96,8% | porsi UNK klaster 34 |
| c38_size | 518 | ukuran klaster 38 |
| c38_alert | 100,0% | rasio alert klaster 38 |
| c38_unk | 1,4% | porsi UNK klaster 38 |
| c43_size | 1.502 | ukuran klaster 43 |
| c43_alert | 3,8% | rasio alert klaster 43 |
| c43_unk | 18,2% | porsi UNK klaster 43 |
| n_clusters_used | 23 | klaster LSTM yang terisi pada data uji |
| unk_top2_share | 62,7% | porsi dua template UNK teratas |
| train_gpu | NVIDIA GeForce RTX 5060 Laptop GPU | GPU pelatihan |
| train_python | 3.11.9 | Python pelatihan |
| train_torch | 2.11.0+cu128 | PyTorch pelatihan |
| analysis_python | 3.12.16 | Python analisis |
| analysis_torch | 2.15.0+cpu | PyTorch analisis |
| cfg_type | lstm | configs/train.yaml model.type |
| cfg_embed_dim | 64 | configs/train.yaml model.embed_dim |
| cfg_hidden_dim | 128 | configs/train.yaml model.hidden_dim |
| cfg_num_layers | 2 | configs/train.yaml model.num_layers |
| cfg_dropout | 0,2 | configs/train.yaml model.dropout |
| cfg_batch_size | 512 | configs/train.yaml train.batch_size |
| cfg_epochs | 20 | configs/train.yaml train.epochs |
| cfg_lr | 0,001 | configs/train.yaml train.lr |
| cfg_weight_decay | 0,0 | configs/train.yaml train.weight_decay |
| cfg_grad_clip | 1,0 | configs/train.yaml train.grad_clip |
| cfg_early_stop_patience | 3 | configs/train.yaml train.early_stop_patience |
| cfg_amp | False | configs/train.yaml train.amp |
| cfg_num_workers | 0 | configs/train.yaml train.num_workers |
| drain_depth | 4 | Drain3 depth |
| drain_sim_th | 0,4 | Drain3 sim_th |
| seed | 42 | seed |
| burst_gap | 300 | jeda gerombolan (detik) |
| control_margin | 60 | jarak kontrol (menit) |
| hdb_subsample | 100.000 | subsampel HDBSCAN |
| hdb_min_size | 200 | min_cluster_size HDBSCAN |
