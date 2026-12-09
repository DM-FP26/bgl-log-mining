# E1 - EDA

Status: done
Date: 2026-12-09
Branch: `eda-driven`

## Goal

Measure the data so every row of the E2 decision table has evidence. No
pipeline parameter is locked here. The masks used are provisional.

## Commands

```bash
python scripts/e1_eda.py prep --force      # 31 seconds, writes parquet + tables
python scripts/e1_eda.py analyse           # ten analyses
python scripts/e1_eda.py analyse --only 3 4
python scripts/e1_eda.py all --sample 200000 --force   # fast path
```

Outputs: `reports/tables/e1_*.csv`, `reports/figures/e1_*.png`, the number
summary in `reports/tables/e1_findings.json`.

Note: the log uses local time (UTC-7). Converting `epoch` to UTC shifts the
stamp by +7 hours. Durations are unaffected.

## Findings and the decisions they support

| # | Finding | Numbers | Decision it feeds |
|---|---|---|---|
| 1 | Chronological stream, 215 days, no empty days | inter-line gap p50 0.026 s, p99 2.09 s, max 49 h; 17,336 gaps > 60 s, 1,006 > 1 h; 4,981 h total inside gaps > 60 s | split boundaries, train/validation/test gap |
| 2 | Dirty data small but real | 10 unparseable continuation lines, 4 exact duplicate lines, 8 non-ASCII lines, 306 lines without node-repeat, 8 garbled repeats, 34,470 empty messages, 314 node `-`, 27,039 `UNKNOWN_LOCATION`, longest line 928 chars | parser rules, `<EMPTY>` policy, cleaning |
| 3 | The label is the line tag, not severity | 348,460 alerts (7.34%); 41 tags; `KERNDTLB` 43.8%, top five 92.0%; 10 tags under 10 lines; alert levels: `FATAL` 348,398, `FAILURE` 62; only 40.7% of `FATAL` lines are alerts | label definition, metric choice, whether severity is used |
| 4 | Alerts arrive in huge bursts, mostly from one node | median inter-alert gap 0.10 s, p90 0.22 s; at a 60 s gap: 968 bursts, largest 152,183 alerts (one burst); 99.9% of alerts sit in multi-alert bursts | window and label rule, pre-alert design, handling of one-node dominance |
| 5 | Alerts concentrate in time and source | June 2005: 224,979 alerts (64.6%), January 2006: 473; 31,375 alert nodes, top 10 44.1%, one node 43.7%; `KERNEL` 81.6%, `APP` 18.3% | split strategy, confound control, stratification |
| 6 | Messages vary heavily at the surface | 358,352 exact unique messages, 4,372 provisional templates (82x ratio); 73.8% of lines differ from their template sample; length p50 26, p99 180, max 838; 34,470 empty | mask scope, template method, empty-message policy |
| 7 | The vocabulary keeps growing | 31 weeks; only 162 templates appear in the first week; 3,967 of 4,372 templates first appear after day 30; 57.4% of lines use first-week templates; last-week novelty 23.9% | vocabulary policy, unseen-event policy, chronological split warning |
| 8 | Event-based windows | sizes 10 to 240 events, half and full step; windows with an alert 8.2% to 11.7%; mixed labels 1.5% to 6.1%; all-alert 6.7% down to 5.6% | window size, step, label rule |
| 9 | Pre-alert windows are almost always circular | 99.7% of alerts have another alert within the previous 60 s (mean 658); within 300 s 99.8% (mean 2,269) | pre-alert definition, control definition, ban on uniform controls |
| 10 | Pattern viability is doubtful | top template `generating core` has 1.7M lines and alert rate 0; three alert-only templates: `data TLB error interrupt` 152,734, `data storage interrupt` 63,493, `ciod ... error` 26,546; pair lift reaches 231 but on only 66 minutes | whether pattern mining proceeds, time-matched controls |

## Notes and risks

- One node, `R30-M0-N9-C:J16-U01`, contributes 152,185 alerts (43.7%). Any
  claim about alert patterns must name it; otherwise clustering will be
  dominated by a single source.
- The label is nearly identical to level `FATAL`, but not identical: 62
  alerts are level `FAILURE`, and 59.3% of `FATAL` lines are not alerts.
- Templates come from a provisional canonicalisation (numbers, hex, MAC, IP,
  node). This is not the E2 decision. 4,372 templates is a loose upper bound.
- The largest time gap is 49 hours. The split needs a gap, not just percentage
  cuts.
- Analyses 8 and 9 use the raw line order. The eight identical-timestamp lines
  do not change the direction of any finding.

## Outputs

- `data/interim/e1_events.parquet` (not committed), 4,747,953 parsed lines
- `reports/tables/e1_01` through `e1_10` and `e1_templates.csv`
- `reports/figures/e1_01`, `e1_03`, `e1_04`, `e1_05`, `e1_07`
- `reports/tables/e1_findings.json`

## Next

E2: fill the 15-row decision table from `reports/tables/e1_*`, then sign it
before E3.
