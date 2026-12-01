# References

Verification status date: **2026-11-23**; metadata re-checked **2026-11-30** against the Crossref and OpenAlex APIs. Window for requirement (d): journal articles from IEEE or ScienceDirect, published within the last five years (Nov 2021 or later).

**Rule for everyone (including Claude Code): never invent a bibliographic detail.** Fields marked `CONFIRM` were not captured from the publisher page; open the DOI or URL and fill them in. S09 step 2 covers this.

## A. The five journal references counted for requirement (d)

| # | Citation (IEEE style) | Publisher / journal | Link | Verified | CONFIRM |
|---|---|---|---|---|---|
| [1] | M. Landauer, S. Onder, F. Skopik, and M. Wurzenberger, "Deep learning for anomaly detection in log data: A survey," *Machine Learning with Applications*, vol. 12, Art. no. 100470, Jun. 2023. | Elsevier (ScienceDirect) | doi:10.1016/j.mlwa.2023.100470 | Crossref + OpenAlex, 2026-11-30 | nothing |
| [2] | F. Skopik, M. Wurzenberger, G. Höld, M. Landauer, and W. Kuhn, "Behavior-based anomaly detection in log data of physical access control systems," *IEEE Trans. Dependable Secure Comput.*, vol. 20, no. 4, pp. 3158–3175, Jul. 2023. | IEEE Transactions on Dependable and Secure Computing | doi:10.1109/TDSC.2022.3197265 | Crossref + OpenAlex, 2026-11-30; first published online in 2022 | nothing |
| [3] | X. Ma, H. Zou, P. He, J. Keung, Y. Li, X. Yu, and F. Sarro, "On the influence of data resampling for deep learning-based log anomaly detection: Insights and recommendations," *IEEE Trans. Softw. Eng.*, vol. 51, no. 1, pp. 243–261, Jan. 2025. | IEEE Transactions on Software Engineering | doi:10.1109/TSE.2024.3513413 | Crossref + OpenAlex, 2026-11-30 | nothing |
| [6] | X. Ma, J. Keung, P. He, Y. Xiao, X. Yu, and Y. Li, "A semisupervised approach for industrial anomaly detection via self-adaptive clustering," *IEEE Trans. Ind. Informat.*, vol. 20, no. 2, pp. 1687–1697, Feb. 2024. | IEEE Transactions on Industrial Informatics | doi:10.1109/TII.2023.3280246 | Crossref + OpenAlex, 2026-11-30 | nothing |
| [7] | Y. Lee, J. Kim, and P. Kang, "LAnoBERT: System log anomaly detection based on BERT masked language model," *Applied Soft Computing*, vol. 146, Art. no. 110689, Oct. 2023. | Elsevier (ScienceDirect) | doi:10.1016/j.asoc.2023.110689 | Crossref, 2026-11-30; findings from the arXiv preprint abstract | nothing |

Numbers match `reports/laporan-draft.md` (order of first appearance); [4], [5], [8], [9] are the background and dataset citations in section B.
The publisher pages (IEEE Xplore, ScienceDirect) were not opened; a human should click each DOI once before submitting.

### What each reference is used for

| # | Use in the report |
|---|---|
| [1] | Survey of deep learning on log data: log parsing, encoding of unstructured logs, LSTM-based sequence models (chapters II.1, II.3) |
| [2] | Unsupervised, sequence-aware analysis of unstructured textual event data; supports the idea of learning "normal behaviour" without labels (chapter II.6) |
| [3] | Class imbalance in log anomaly datasets and why accuracy alone is misleading; justifies reporting per-class and window-level ratios (chapters II, IV.6) |
| [6] | Clustering-based approach for log data; supports using clustering rather than only classification (chapters II.4, II.6) |
| [7] | A BGL-evaluated BERT-based, parser-free alternative to our Drain3 + LSTM pipeline; contrast in related work (chapter II.6) |

### Spare (if one of the five fails verification or the lecturer rejects it)

- *LogDLR: Unsupervised cross-system log anomaly detection through domain-invariant latent representation*, IEEE Trans. Dependable Secure Comput., vol. 22, no. 4, pp. 4456–4471, 2025, doi:10.1109/TDSC.2025.3548050. CONFIRM the author list on IEEE Xplore.

## B. Dataset and background citations (not counted for requirement (d))

- J. Zhu, S. He, P. He, J. Liu, and M. R. Lyu, "Loghub: A large collection of system log datasets for AI-driven log analytics," in *Proc. IEEE Int. Symp. Softw. Rel. Eng. (ISSRE)*, 2023, pp. 355–366. (IEEE conference paper; published 9 Oct 2023; the arXiv v3 is dated 13 Sep 2023.) Cite the IEEE ISSRE 2023 version, not the 2020 arXiv v1.
- A. Oliner and J. Stearley, "What supercomputers say: A study of five system logs," in *Proc. IEEE/IFIP Int. Conf. Dependable Syst. Netw. (DSN)*, 2007, pp. 575–584. (Origin of the BGL logs and alert tags.)
- Background (title, authors, venue, pages and DOI confirmed on Crossref, 2026-11-30): P. He, J. Zhu, Z. Zheng, and M. R. Lyu, "Drain: An online log parsing approach with fixed depth tree," ICWS 2017; M. Du, F. Li, G. Zheng, and V. Srikumar, "DeepLog: Anomaly detection and diagnosis from system logs through deep learning," ACM CCS 2017.

## C. Citation style

Use IEEE numeric style in the report ([1], [2], ...) in order of first appearance. Section A already uses the report's numbers.

## D. Open question for the humans

The lecturer asked for international **journals** from IEEE or ScienceDirect. All five references in section A are journal articles. The dataset paper (Loghub) is an IEEE conference paper and is cited only as the dataset source.
