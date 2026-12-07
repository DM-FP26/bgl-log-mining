# Blockers

## S06: resolved

Nafi provided `data/raw/BGL.log`. S02 preprocessing produced the metadata and windows required by S06, so the Zenodo DNS issue no longer blocks this stage.

## Push to main: open (2026-12-07)

Local `main` has two commits ahead of `origin/main` (`e063241` S06 cluster names, `a00ee7c` S07 evaluation), but `git push origin main` fails:

```
remote: Permission to DM-FP26/bgl-log-mining.git denied to najwarjombi.
fatal: ... The requested URL returned error: 403
```

The machine is authenticated as GitHub user `najwarjombi` (id 226876807), which has no write access to `DM-FP26/bgl-log-mining`. Resolution: an org owner invites `najwarjombi` as a collaborator with **Write** permission (or adds the account to `DM-FP26` with write), or a PAT with `repo` scope is provided. Then rerun `git push origin main`.
