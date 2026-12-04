# Runtime Data

Everything market-intel keeps lives only in its PRIVATE companion, committed and pushed with it,
or in this machine's local root for losable caches. This repository holds none of it and has no
fallback location: readers report an uninitialized state, writers fail with setup guidance.
[layout.json](layout.json) is the one definition of the tree; the generated view is under Layout
below. Code names an address (such as `observations`) and `fleet_guards.runtime.layout` decides the
path, so no script spells a companion path.

## Initialize

Set up the companion with [CONFIG.md](CONFIG.md). The companion is found by `--config-dir`, then
`MARKET_INTEL_CONFIG`, then the proven sibling `market-intel-config`; `MARKET_INTEL_DATA_DIR` is
retired and refused with a rename instruction. Writers create a node's parent folder on first use
and refuse a destination outside the companion or the local root. The companion stays PRIVATE
because it was created private and its commit and push hooks check it, not because the runtime
proves it.

## What Gets Written

| Writer | Node |
|---|---|
| `incident_helper.py --apply`, one observation per source used (step 6) | `observations`, this machine's lane |
| `console.py --refresh`, the explicit inventory snapshot | `inventory` (local) |
| `verify_matrix.py` and `l0_verify.py` during a refresh | `github-cache`, `link-cache` (local) |
| `feedback-bump.py --out`, the ledger summary a refresh reads | `feedback` (local), or the path given |
| A catalog refresh (reference/refresh-protocol.md) | `discovery-state` |
| The companion's own setup and check helpers, never the skill | `source-checks`, `evidence`, `probes`, `account-inventory`, `pending-registrations`, `setup-log` |

Each machine appends only its own ledger lane, named by `CLAUDE_MACHINE_ID`; an unset id fails the
write, and readers merge every lane. Files are replaced atomically through a sibling `*.tmp`, under a
machine-local lock, so a failed write keeps the previous file and returns nonzero. Nothing here
commits automatically; commit through the companion's own workflow. Catalog browsing reads no DATA
and collects no inventory; `console.py --refresh` reads `source-checks` and merges it into the
snapshot's companion block.

## Retention

Protected nodes (`observations`, `source-checks`, `setup-log`, `reports`, `research`, `evidence`,
`maintenance`) are never selected for retirement. `probes` holds raw captures that are superseded
once their conclusions land in `source-checks` or `evidence`; retire them with skill-smith's
`storage_contract.py plan` after that review. Local nodes are losable and rebuilt by the command each
one names.

## Upgrading From Schema 1

`python skills/market-intel/scripts/config_cli.py migrate` prints the plan and `--apply` moves every
tracked file (`git mv`), rewrites the evidence references in `source-checks` and stages the result.
Ignored files exist only on the machine that wrote them, so every machine then runs
`python skills/market-intel/config/migrations/0002_local.py --apply` once: it moves credential
projections to `secrets/sources/`, session snapshots to `secrets/snapshots/`, caches to the local
root and helper captures under `data/probes/`, byte for byte. Point the credential store's
projection targets at `secrets/sources/` before the next materialize.

## Recovery

Restoring the companion clone restores everything committed. Credentials follow the selected
storage mode: restore the credential store and regenerate `secrets/sources/<slug>.env`; never
restore those files from Git history or another machine. Session snapshots are bound to the user and
machine that wrote them. A clone, a schema check or a valid registry does not prove a provider works;
run one bounded operation in the host before calling recovery complete.

## Layout

<!-- generated:layout -->
Generated from `layout.json`. Code asks for an address; the tree decides the path.

- `config/`: owner-written settings, never written by the skill
  - `registry.json` `registry`: Configured sources: one entry per source with its route, client and whether it is enabled (validated by `config.schema.json` document `registry`).
  - `sources/` `sources`: One folder per configured source: client connection template, environment template, setup notes and any local launcher.
  - `helpers/` `helpers`: The owner's setup, registration, credential projection and probe helpers; run by the owner and by machine restore, never on the research path.
- `secrets/`: credentials, never printed
  - `sources` `source-credentials`: Folder of credential files, one per source: <source>.env, or a JSON key document; a projection of the owner's credential store, never edited by hand (written by the owner; local, ignored, recovery credential-store).
  - `sessions` `client-sessions`: Folder of saved login sessions of library clients, one subfolder per client (local, ignored, recovery re-login).
  - `snapshots` `session-snapshots`: Folder of encrypted browser session snapshots with a receipt naming the selected one; readable only by the user and machine that wrote them (written by the owner; local, ignored, recovery never-regenerate).
- `data/`: everything else the skill keeps
  - `observations/{machine}.jsonl` `observations`: One observation per source used in a research run (step 6), appended to this machine's lane; the catalog refresh reads every lane (protected).
  - `source-checks.json` `source-checks`: Per-source health, dated capability checks and repair observations, keyed by source; recorded by the owner's helpers and merged into the inventory (written by the importer; protected).
  - `account-inventory.json` `account-inventory`: Which account and credential projection backs each configured source; never any credential value (written by the importer; rebuild: `python config/helpers/account_inventory.py`).
  - `pending-registrations.md` `pending-registrations`: Sources that setup found but that still need an owner action, such as a signup or a key (written by the importer).
  - `setup-log.jsonl` `setup-log`: Append-only record of each registration change the owner's setup helper applied, with its result (written by the importer; protected).
  - `discovery/` `discovery`: group.
    - `state.md` `discovery-state`: Pending source candidates and the reasons earlier candidates were rejected; read and updated by each catalog refresh.
    - `inbox/{machine}.jsonl` `discovery-inbox`: Unreviewed candidate sources from surface scans, one lane per machine; cleared into the discovery state during a refresh (written by the importer).
  - `reports/` `reports`: Final research and maintenance reports the owner kept, one dated folder per topic with its cited evidence (written by the owner; protected).
  - `research/` `research`: Working material behind kept research: captures, intermediate runs and analysis, one folder per topic (written by the owner; protected).
  - `evidence/` `evidence`: Proof behind source checks: account, route and repair captures, one dated folder per operation (written by the importer; protected).
  - `probes/` `probes`: Raw captures of source probes and reads; superseded once their conclusions land in source checks or evidence (written by the importer).
  - `maintenance/` `maintenance`: Records of storage and pipeline maintenance: working notes, receipts and preserved history bundles (written by the owner; protected).
- local, `%LOCALAPPDATA%/skill-local/market-intel-<id8>/`: losable caches, logs and scratch
  - `inventory.json` `inventory`: This machine's snapshot of installed clients and configured sources, merged with source checks; guides setup, never grants readiness (rebuild: `python skills/market-intel/scripts/console.py --refresh`).
  - `cache/github.json` `github-cache`: Cached repository metadata used by catalog verification (rebuild: `python skills/market-intel/scripts/verify_matrix.py`).
  - `cache/links.json` `link-cache`: Cached link, package and repository checks used by catalog verification, kept for seven days (rebuild: `python skills/market-intel/scripts/l0_verify.py`).
  - `feedback.json` `feedback`: Summary of recorded observations per source since the last refresh, read by the next catalog refresh (rebuild: `python skills/market-intel/scripts/feedback-bump.py --out`).
  - `locks/{lock}.lock` `locks`: Writer locks that serialize updates to one file on this machine.
  - `scratch/` `scratch`: Temporary checkouts and working files of a catalog refresh.

Skeleton: `.companion`, `.skill-config.json`, `README.md`, `.gitignore`, `notes/` (the owner's, never read by the skill).
<!-- /generated:layout -->
