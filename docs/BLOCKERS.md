# Blockers

## S06: resolved

Nafi provided `data/raw/BGL.log`. S02 preprocessing produced the metadata and windows required by S06, so the Zenodo DNS issue no longer blocks this stage.

## Push to main: resolved (2026-12-07)

Local `main` has two commits ahead of `origin/main` (`e063241` S06 cluster names, `a00ee7c` S07 evaluation), but `git push origin main` fails:

```
remote: Permission to DM-FP26/bgl-log-mining.git denied to najwarjombi.
fatal: ... The requested URL returned error: 403
```

The machine was authenticated as GitHub user `najwarjombi` (id 226876807), which had no write access to `DM-FP26/bgl-log-mining`. Nafi granted access on 2026-12-07; `git push origin main` then succeeded (`a6cb760..7079e80`).
