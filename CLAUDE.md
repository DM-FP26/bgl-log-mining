# CLAUDE.md: standing orders for Claude Code

Project: **BGL log mining**, a university Data Mining final project (FP).
You are the executing engineer. A human (Nafi) owns decisions. The blueprint in `docs/` owns the plan.
Read this file at the start of every session, then read `docs/PROGRESS.md` to see where we are.

## 1. Mission and current scope

Turn the raw Blue Gene/L (BGL) supercomputer logs from Loghub into event sequences, learn sequence embeddings with LSTM/GRU, cluster them, and mine frequent patterns that precede alerts. Report the numbers honestly.

Stages **S00 to S06 are done** and are the whole committed pipeline:

- S00 scaffold, S01 data + EDA, S02 preprocessing, S03 pattern mining,
- S04 training code + GPU hand-off, S05 GPU results + embeddings, S06 clustering.

**S10 is done**: a 12-slide Indonesian progress deck for the lecturer, `reports/slides/progress-fp.pptx`, built by `scripts/s10_build_slides.py` from `configs/slides.yaml` and `reports/results.json`.

**S07 to S09 are plan only.** Their specs live in `docs/stages/` and nothing implements them. Do not claim their outputs exist. `S11` (break-it-on-purpose demos, one per student) is still open; Nafi picks the scenarios.

## 2. Read order

1. `docs/00-overview.md`
2. `docs/01-requirements-traceability.md`
3. `docs/03-conventions-and-contracts.md`
4. `docs/04-lecturer-additions.md` (slides = S10, break-it-on-purpose demos = S11)
5. The spec of the stage you are about to run: `docs/stages/Sxx-*.md`
6. `docs/references.md` (whenever you write anything that cites papers)

## 3. Working rules

1. **Order.** S00 to S06 are frozen unless Nafi asks for a change. S07 onward follows the specs.
2. **Specs are firm about outputs and checks, loose about tuning.** If the data contradicts a default, fix the cause, record it in the stage note, move on.
3. **A finished stage needs all four:** every "Definition of done" check passes, an Indonesian note in `docs/notes/` plus an English one in `docs/notes/en/` (format in `docs/notes/README.md`), `docs/PROGRESS.md` updated, and a commit `Sxx: <what>`.
4. **Never fabricate numbers.** Every number in notes, deck or README comes from a file under `reports/`. `reports/results.json` is the single source of truth.
5. **Reproducible.** Seed 42 from config. Scripts are idempotent (cache outputs, `--force` recomputes). Every script has `--sample` for a fast run.
6. **Data hygiene.** Never commit `data/raw`, `data/interim`, parquet files, `*.log` under `data/`, or the local `figures/` and `out/` scratch directories.
7. **Windows-first.** Use `pathlib`; read logs as UTF-8 with `errors="replace"`; guard entry points with `if __name__ == "__main__":`; `num_workers=0` in DataLoader; give PowerShell commands in docs.
8. **Stop and ask** (write the question to `docs/BLOCKERS.md` and tell Nafi in chat) when: the scope changes; the download is blocked; the dataset counts differ from expected by more than 1%; anything needs credentials or money; you would delete user files or force-push.
9. **Keep it simple.** Plain scripts plus a small package `src/bgllog/`. No Hydra, MLflow or Docker.
10. **Tests.** Light pytest: parsing, windowing and labeling, split leakage, results.json schema, plus one tiny end-to-end smoke test. `pytest -q` must stay green.
11. **Language.** Code, comments, commit messages, docs: English. Notes in `docs/notes/` exist in both languages. The deck and the report draft are Indonesian.

## 4. Commands cheat sheet (PowerShell, from repo root)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e . --no-deps
pytest -q
python scripts/s01_download_and_eda.py --sample
python scripts/s10_build_slides.py
```

On Linux the venv is `.venv/bin/python` and the deck is rebuilt the same way.

## 5. What the repo contains

- `src/bgllog/`: `io` (config, logging, seeding), `parsing`, `windows`, `patterns`, `models`, `train`, `embed`, `clustering`, `schema` (results.json contract).
- `scripts/`: `s01` to `s06`, `s10`, `train.py`, `train_all.ps1`, `check_gpu.py`.
- `reports/`: `results.json`, figures (`eda_*`, `prep_*`, `pat_*`, `clu_*`, `dl_*`), tables, `slides/progress-fp.pptx`.
- `artifacts/`: trained models, cluster models, pattern tables, vocabulary, Drain3 state. `handoff/`: the GPU hand-off package and its metrics.

## 6. The deck rules

The deck reports progress through S06. S07 to S09 appear only as `menyusul` in the stage table. No em dashes, no repository or GitHub talk, two comparison papers only, every number from `reports/results.json`. Edit `configs/slides.yaml` for team and timeline text; edit the script for layout and wording.
