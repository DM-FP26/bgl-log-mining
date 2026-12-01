# Final check (S09, 2026-11-30)

## Check list

- [x] Requirement a: dataset is unstructured (report chapter III.2).
- [x] Requirement b: sample counts stated (report III.2; 4,747,963 lines, 474,795 windows).
- [x] Requirement c: deep learning used and documented (III.4, IV.4).
- [x] Requirement d: five journal references from IEEE/Elsevier, 2023 to 2025, cited in chapter II and in the bibliography. Metadata checked on Crossref/OpenAlex; **publisher pages not opened** (human to click each DOI).
- [x] Requirement e: EDA, preprocessing, training, testing/evaluation, results analysis are report sections.
- [x] Requirement f1: Streamlit app runs from a fresh clone (Linux, new venv). **Windows not tested.**
- [x] Requirement f2: report draft complete (humans polish and format).
- [x] Requirement f3: source code in the repo, README with run instructions. **Not pushed yet.**
- [x] Defense pack complete; a cheat card per role. **Four member names still blank.**
- [x] Rendered documents are generated from `reports/results.json` and tables (`python scripts/s09_build_report_data.py --check`: no differences).
- [x] `pytest -q` passes; `requirements.lock.txt` matches the environment (apart from the local editable line); no large files committed.

## Cross-consistency

| Pair | How checked | Mismatches |
|---|---|---|
| Report, defense pack, mock viva, README | Rendered from one value dictionary | none |
| App headline numbers | App reads `results.json` at run time | none |
| `docs/limitations.md` and stage notes (typed by hand) | Key numbers read against result files | none found in limitations; S06 description of cluster 34 corrected in S07 |
| Reference numbers: report, defense pack, app "Tentang" | `docs/references.md` renumbered to report order | fixed |

## Still needs a human

1. Group number, five names and student IDs, lecturer name (`[ISI: ...]` in the report and defense pack; `app.team` in `configs/default.yaml`). Edit the files in `docs/templates/` and re-run S09 with `--force`, **before** hand-polishing the outputs.
2. Click the DOI links of the references; confirm the lecturer accepts them.
3. Try the app on a Windows laptop.
4. Approve `git push` and the `v1.0` tag.
