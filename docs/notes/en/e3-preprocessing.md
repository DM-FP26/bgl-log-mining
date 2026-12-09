# E3 - Preprocessing

Status: done
Date: 2026-12-09
Branch: `eda-driven`

## Goal

Implement the E2 table without adding parameters. Every rule here comes from
`docs/decisions/DECISION-LOG.md`.

## Decision to code map

| E2 decision | Module |
|---|---|
| structural parser, 10 broken lines dropped, `<EMPTY>` | `src/bgllog/parsing.py` |
| masks for numbers, hex, MAC, IP, node | `src/bgllog/masking.py` |
| deterministic templates, train-only vocabulary | `src/bgllog/vocab.py` |
| chronological split with a gap of at least 1 hour | `src/bgllog/split.py` |
| 30-event windows, step 30 | `src/bgllog/windowing.py` |
| orchestration and outputs | `scripts/e3_preprocess.py` |

## Commands

```bash
python scripts/e3_preprocess.py --force
python scripts/e3_preprocess.py --sample 200000 --force
python -m pytest tests/ -q
```

Full run: 57 seconds.

## Outputs

- `data/processed/windows_X.npy` - 158,263 x 30 int32 template ids, not committed
- `data/processed/windows_meta.parquet` - split, start/end time, alert count, label
- `data/processed/vocab.json` - 921 entries including `<UNK>` at id 0
- `reports/tables/e3_manifest.json` - every acceptance number

## Acceptance

| Check | Result |
|---|---|
| lines parsed | 4,747,953 of 4,747,963 (10 continuation lines dropped) |
| empty messages | 34,470, kept as `<EMPTY>` |
| template count | 4,372, identical to E1 (0.0000% difference) |
| vocabulary | 921 ids: `<UNK>` plus 920 templates with at least 5 train occurrences |
| train / validation / test | 3,320,804 / 722,517 / 704,632 events |
| windows | 110,693 / 24,083 / 23,487, total 158,263 |
| positive windows | 8.81% overall (train 9.15%, validation 7.08%, test 8.94%) |
| UNK in val / test | 19.44% / 68.45% |
| leakage | no event in two splits; boundaries cut at gaps of at least 1 hour |
| tests | 24 passed |

## Risks and notes

- 68.45% UNK in test is not a bug: it is the drift measured in E1.7. Every
  E4-E5 metric must be reported twice, with and without UNK.
- `--sample` skips the full-corpus template tolerance; that path only checks
  the plumbing, never counts as a result.
- `vocab.json` stores masked templates, not raw messages, so it is safe to
  commit.
- No test number was used to choose anything in E3.

## Next

E4: baselines and representations, consuming `windows_X.npy` and
`windows_meta.parquet` unchanged.
