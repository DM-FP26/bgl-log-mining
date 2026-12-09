# E0 - Setup and dataset verification

Status: done
Date: 2026-12-09
Branch: `eda-driven`

## Goal

Prove that the BGL log and the working environment are trustworthy before
any analysis starts. No message-content analysis happens at this stage.

## Inputs

- `data/raw/BGL.log` (709 MB, valid ASCII/UTF-8), never committed.
- `configs/base.toml` holds the seed, paths, and the published Loghub
  figures.

## Commands

```bash
python scripts/e0_setup.py --force     # full scan, writes the manifest
python scripts/e0_setup.py             # idempotent, reuses the manifest
python scripts/e0_setup.py --sample    # first 200,000 lines
```

Full scan runtime: about 10 seconds.

## Results

Numbers come from `reports/tables/e0_dataset_manifest.json`.

| Metric | Local value | Published Loghub figure | Difference |
|---|---|---|---|
| line count | 4,747,963 | 4,747,963 | 0.0000% |
| alerts (label not `-`) | 348,460 | 348,460 | 0.0000% |
| non-alerts (label `-`) | 4,399,503 | derived | - |

Additional checks:

| Check | Result |
|---|---|
| SHA-256 | `666130b15ef44eb32fd02bd053e6c6e007c37696b5e7e8b9d8e45b729876a5d2` |
| time range | 2005-06-03 15.42.50 to 2006-01-04 08.00.05 (214.679 days) |
| chronological order | 0 non-monotonic lines |
| identical consecutive timestamps | 8 lines |
| encoding | valid UTF-8, 0 lines needed character replacement |
| line endings | pure LF, 0 CRLF lines |
| fields per line | minimum 9, maximum 102 |
| empty messages (exactly 9 fields) | 34,470 lines |
| alert tags | 41 |

An empty message is a line that stops right after the level field
(`RAS KERNEL INFO`) with no message body.

## Decisions

No pipeline decisions at E0. Only dataset identity and environment are
recorded. Every parameter still waits for E2.

## Notes and risks

- Eight lines share a microsecond timestamp with the previous line. Their
  relative order cannot be verified from the file. Watch this when building
  windows in E3.
- Three largest alert tags: `KERNDTLB` (152,734), `KERNSTOR` (63,491),
  `APPSEV` (49,651). Full label distribution comes in E1.
- Gate passed: both published figures differ by 0%, far below the 1% limit.

## Outputs

- `reports/tables/e0_dataset_manifest.json`
- `reports/tables/e0_dataset_manifest_sample.json`
- `reports/results.json` (empty contract)
- `docs/decisions/DECISION-LOG.md` (empty skeleton)
- `configs/base.toml`, `.gitignore`, `README.md`

## Next

E1: the ten EDA analyses from `docs/V2-SPEC.md` section 4.
