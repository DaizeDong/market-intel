# Runtime Data

Real observations, inventory and caches live only in the PRIVATE companion's `data/` directory,
committed and pushed with the companion. This repository holds none of them and has no fallback
location: readers report an uninitialized state, writers fail with setup guidance.
[storage.contract.json](storage.contract.json) declares every companion path with its producer,
consumer and retention class; this page explains how to set it up and keep it.

## Initialize

Create `data/` inside the companion after [CONFIG.md](CONFIG.md) setup. Writers never create it and
never use the companion root instead. `MARKET_INTEL_DATA_DIR`, when set, must name that same
directory. Writers resolve each destination once per write and refuse any path outside the
companion's Git worktree, inside Git metadata or inside this source tree. They check paths only;
the companion stays PRIVATE because it was created private and its commit and push hooks check it,
not because the runtime proves it.

## What Gets Written

| Writer | Path below `data/` |
|---|---|
| `incident_helper.py --apply`, one observation per source used (step 6) | `metrics/live-runs.jsonl.d/<machine id>.jsonl` |
| `console.py --refresh`, the explicit inventory snapshot | `inventory/availability-cache.json` |
| `verify_matrix.py` and `l0_verify.py` during a refresh | `cache/gh-api-cache.json`, `cache/l0-cache.json` |
| `feedback-bump.py --out`, the ledger summary a refresh reads | `reports/feedback.json` |
| The companion's own check import and registration helpers, never the skill | `registry-observations.json`, per-source health and dated capability checks |

Each machine appends only its own ledger lane, named by `CLAUDE_MACHINE_ID`; an unset id fails the
write, and readers merge every lane. Inventory is replaced atomically through the declared
`.staging/` paths, so a failed write keeps the previous snapshot and returns nonzero. Nothing here
commits automatically; commit through the companion's own workflow. Catalog browsing reads no DATA
and collects no inventory; `console.py --refresh` reads `registry-observations.json` and merges it
into the snapshot's companion block.

## Retention

The contract classes every path as `core` (kept), `rebuildable` (regenerated on demand, such as
caches and inventory) or `retired` (old namespaces that refuse new writes, such as the root
`metrics/**` ledgers). It declares a 64 MiB working budget, excluding Git metadata, as a review
threshold: going over it means reviewing dependencies, not discarding core data. A path is retired
only after its final conclusions and cited evidence are kept elsewhere in the companion.

## Recovery

Restoring the companion clone restores everything committed. Credentials follow the selected
storage mode: under Mode B with a vault projection, restore the vault and its key, then regenerate
`secrets/<slug>.env`; never restore those files from Git history or another machine. A clone, a
schema check or a valid registry does not prove a provider works; run one bounded operation in the
host before calling recovery complete.
