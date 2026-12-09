# S06. Clustering

## Execution
1. Used the processed window metadata, S02 split arrays, and S05 LSTM/GRU embeddings. For the deep representations, test/validation windows first went through the S02 OOV backoff: 127 of 157 event ids absent from the train vocabulary were projected onto the closest train-seen template (character n-gram TF-IDF cosine >= 0.4), cutting the test UNK token share from 60.5% to 25.1%. The next-event metrics still use the raw UNK windows.
2. Built L2-normalized bag-of-events vectors. Fit TF-IDF, SVD, and deep-embedding scalers on train only; transformed validation and test with those fitted objects.
3. Swept the configured K-Means values. Selected each representation's `k` using validation silhouette on at most 10,000 validation rows; ties prefer smaller `k`. After the OOV fix the GRU validation silhouette (0.72255, k=24) exceeded LSTM (0.70976, k=48) by 0.0128, more than the 0.01 tolerance, so GRU became the primary deep representation.
4. Evaluated the selected K-Means models on test and repeated each with seeds 42, 43, and 44. Saved each model together with its fitted scaler or TF-IDF/SVD transform in `artifacts/clusters/kmeans_<repr>.joblib`.
5. Fit HDBSCAN on a 100,000-row `has_alert`-stratified train subset after 10-dimensional UMAP reduction. Scikit-learn HDBSCAN has no `predict`, so test assignments use nearest neighbors in the fitted UMAP training space; unprojectable test rows remain noise.
6. Generated the test scatter sample using a 30,000-row `has_alert`-stratified selection, then excluded non-finite UMAP coordinates.
7. Wrote the metric and sweep tables, GRU K-Means test cluster profiles, six figures, and the clustering/sanity sections in `reports/results.json`.

## Results

| Test representation | Selected k | Silhouette | Alert-tag NMI | Alert-window share | Three-seed binary-alert NMI (mean ± SD) | Three-seed binary-alert ARI (mean ± SD) |
|---|---:|---:|---:|---:|---:|---:|
| Bag-of-events | 24 | 0.8294 | 0.0407 | 8.43% | 0.0326 ± 0.0001 | -0.0740 ± 0.0015 |
| TF-IDF+SVD | 24 | 0.8906 | 0.0364 | 8.43% | 0.0328 ± 0.0002 | -0.0771 ± 0.0002 |
| LSTM | 48 | 0.4486 | 0.1564 | 8.43% | 0.1247 ± 0.0100 | 0.0488 ± 0.0088 |
| GRU | 24 | 0.6135 | 0.1792 | 8.43% | 0.1572 ± 0.0032 | 0.0773 ± 0.0030 |

HDBSCAN on GRU produced 98 train clusters. On test, its silhouette was 0.5206, alert-tag NMI 0.0731, noise ratio 28.04%, and unprojectable ratio 0.87%. The shuffled-label sanity NMI for GRU was 0.000149 for binary alerts and 0.001525 for alert tags; shuffled values were near zero for all representations.

The test profiles contain 15 occupied clusters although the selected GRU K-Means model has `k=24`; the other centroids are train-only. Four interpretable examples:
- Cluster 16: 3,320 windows; 87.9% contain alerts, 2,514 are `APPSEV`, dominated by `ciod` login/error-prefix messages. `APPSEV` F1 is 0.715.
- Cluster 20: 28,977 windows (40.7% of test); only 0.4% contain alerts and 99.1% of its tokens are UNK, the post-training counter dumps.
- Cluster 5: 11,809 windows; 0.3% contain alerts, dominated by `iar <*> dear <*>` and empty messages.
- Cluster 17: 7,514 windows; 35.1% contain alerts and mixes program-image load failures, dead debugger messages and kernel termination (`KERNTERM` recall 0.996 but precision 0.069).

## Interpretation and caveats
Silhouette measures separation, not alert relevance: TF-IDF+SVD still has the highest test silhouette, while GRU has the highest alert-tag NMI. The OOV backoff raised tag NMI from 0.0959 (LSTM) to 0.1792 (GRU) and made binary-alert ARI positive (0.0773). GRU alert purity is 95.10%, still only 3.5 points above the 91.57% non-alert majority, so purity must not be presented alone. Labels were used for validation selection, stratified sampling, metrics, and shuffled-label sanity checks—not to fit K-Means, scalers, SVD, UMAP, or the OOV map. HDBSCAN noise ratio includes its 0.87% non-finite test projections.

## Reproduction
With the project's Python environment and S02/S05 outputs present:

```powershell
python scripts/s06_cluster.py --sample
python scripts/s06_cluster.py
python -m pytest -q
```

The sample run writes beneath `artifacts/sample/` and `reports/sample/`; the full run writes the committed S06 artifacts and updates `reports/results.json`.

## Issues and resolution
The full log was initially unavailable locally and Zenodo resolution failed. After the user supplied `data/raw/BGL.log`, S02 regenerated the local metadata required for S06. The UMAP scatter omits 24 of the configured 30,000 test points because their coordinates were non-finite; the full-size app artifact is therefore 29,976 points. No validation or test rows were used to fit the clustering pipeline.

## Correction and Named Clusters (S07)
- Cluster 20 is the remaining noise pool: 99.1% of its tokens are UNK and only 0.4% of its windows contain alerts, so its name deliberately says noise/counter dump. See `reports/tables/cluster_mixing.csv`.
- All 24 GRU centroids are labeled with descriptive Indonesian names and 6 semantic families in `configs/cluster_names.yaml`, `artifacts/clusters/cluster_profiles.json`, `reports/tables/cluster_profiles.csv`, and `reports/tables/cluster_names_all.csv`; 15 are active in test. The previously committed 48-centroid LSTM catalog (`cluster_names_all48.csv`) is superseded, but the LSTM k=48 metrics remain in the metrics table for comparison.
