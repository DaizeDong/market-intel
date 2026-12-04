# Configuration

Everything market-intel reads from its private companion. The schema is [config.schema.json](config.schema.json); the blocks below are generated from it, [layout.json](layout.json) and the migrations, and the prose around them covers workflows.

Research works without a companion, using whatever tools the host exposes. The companion is needed to keep a registry of the sources you set up, hold their templates and credentials, keep an inventory and record real runs ([DATA.md](DATA.md)). Run the commands below from the root of a full checkout, after `python -m pip install -r requirements.txt`.

## First Setup

<!-- generated:config-setup -->
Discovery: `--config-dir`, then `MARKET_INTEL_CONFIG`, then `MARKET_INTEL_DATA_DIR` when it ends in `data`, then a proven sibling `market-intel-config`.

```bash
python skills/market-intel/scripts/config_cli.py init --config-dir <private-clone>
python skills/market-intel/scripts/config_cli.py doctor
```

Optional groups:

- `registry /tools/*/read_route` is off while absent; turn it on with `set registry /tools/*/read_route/kind <value>` and `set registry /tools/*/read_route/command <value>` and `set registry /tools/*/read_route/args <value>` and `set registry /tools/*/read_route/cwd <value>` and `set registry /tools/*/read_route/runbook <value>`.
<!-- /generated:config-setup -->

After `init`, add sources with `set registry /tools <json-array>` or by editing `config/registry.json`, give each installed source its `config/sources/<slug>/` templates, then run `python skills/market-intel/scripts/verify_config.py`. Data folders are created on first write; [DATA.md](DATA.md) lists them.

## How the Companion Is Organized

The schema owns one document, `config/registry.json`: the sources you set up, one `tools[]` entry each. Only you write it, with `config_cli.py set` or a text editor; the skill never writes configuration. What your helper scripts observe about a source (health, dated capability checks, repair notes) is DATA in the `source-checks` node, `data/source-checks.json`.

Beside the document, [layout.json](layout.json) declares the files the schema cannot describe one by one:

- `config/sources/<slug>/claude.json.template` and `config/sources/<slug>/env.template` (node `sources`): the MCP template and the names of the variables it needs, beside the source's setup notes and any local launcher. [companion-config-spec.md](skills/market-intel/reference/companion-config-spec.md) gives their format.
- `config/helpers/` (node `helpers`): your own setup, registration and probe scripts; the skill never runs them on the research path.
- `secrets/sources/<slug>.env` (node `source-credentials`): the values, a projection of your credential store kept out of Git by the generated `.gitignore`. Nothing in market-intel reads a value; the console only checks that the file exists.

`verify_config.py` is the verify step. It loads the configuration through the generated loader, then checks that every installed source has its templates and that `secrets/sources/` is ignored. It never calls a provider: provider access is proven in the session that uses the source ([host-capabilities.md](skills/market-intel/reference/host-capabilities.md)).

## Upgrading a Companion

To upgrade a companion after a release, run `python skills/market-intel/scripts/config_cli.py migrate`, read the plan, then rerun it with `--apply` and commit in the companion. The plan names every file it writes or removes and never prints a value. A companion from before schema 1 also needs `--previous-release` with the release that was installed before.

Schema 1 replaces the root `registry.json`. Its configuration keys move to `config/registry.json` unchanged, except that a domain written as `name (remark)` keeps the name and moves the remark into `notes`, and a per-entry `comment` joins `notes`. Its observation keys move to `data/registry-observations.json` keyed by slug. The old envelope (`schema_version`, `spec`, `spec_url`) is retired; the companion's `.skill-config.json` stamp replaces it. Companion helper scripts that read the root `registry.json` must read these two files instead.

Schema 2 adopts [layout.json](layout.json). Nothing in `config/registry.json` changes except stored companion paths: read route arguments under `scripts/` now name `config/helpers/`, runbooks under `runbooks/` name `notes/runbooks/`, and a credential path in `notes` names `secrets/sources/`. `data/registry-observations.json` becomes `data/source-checks.json` with its evidence references rewritten. After `migrate --apply`, run `python skills/market-intel/config/migrations/0002_local.py --apply` on every machine for the ignored files ([DATA.md](DATA.md)).

## Switching Companions

Each companion is self-contained, so switching is one variable. Point `MARKET_INTEL_CONFIG` at another companion, or pass `--config-dir` to one command, then run `python skills/market-intel/scripts/config_cli.py where` to see which root and data directory were chosen.

## Model Adapter

`incident_helper.py` drafts incident notes with the operator's separately installed `llmcall` package and inherits its routing, model and timeout policy; `requirements.txt` does not depend on it. Install it into the same Python environment and check the interface with `python skills/market-intel/scripts/model_adapter.py --check`. A missing or incompatible import reports `UNINITIALIZED` and exits 3 before any input is read; the check makes no model request.

## Documents

<!-- generated:config-documents -->
| Document | Path | Shape | Activity |
|---|---|---|---|
| `registry` | `config/registry.json` | single | always active |
<!-- /generated:config-documents -->

## Fields

<!-- generated:config-fields -->
### `registry`

| Pointer | Type | Default | Scope | Override | Description |
|---|---|---|---|---|---|
| `/tools` | array of object | `[]` | shared |  | Configured sources. Empty is valid; verify_config.py reports NOT READY until one entry is installed. |
| `/tools/*/slug` | string | required | shared |  | Kebab-case identifier, unique in the list; names config/sources/<slug>/ and secrets/sources/<slug>.env in the companion. |
| `/tools/*/installed` | boolean | required | per-machine |  | True while this source is set up for use; verify_config.py requires its templates only when true. |
| `/tools/*/matrix_slug` | string or null | `null` | shared |  | The catalog card reference/tools/<matrix_slug>.md this entry maps to; null means the source has no catalog card yet. |
| `/tools/*/matrix_origin` | string or null | `null` | shared |  | The skill whose catalog holds matrix_slug when it is not market-intel; null means market-intel. |
| `/tools/*/domain` | string or null | `null` | shared |  | Routing hint naming the data domain the source serves; null means unclassified. |
| `/tools/*/tier` | string or null | `null` | shared |  | Short pricing summary such as free, freemium or paid; null means not recorded. |
| `/tools/*/transport` | string or null: `"stdio"`, `"http"`, `"sse"`, `"rest"`, `"python-lib"`, `"cli"`, `"brokerage"`, `null` | `null` | shared |  | How the source is reached; null means not recorded. |
| `/tools/*/transports` | array of string | `[]` | shared |  | Further transports the same entry also offers, beyond transport. |
| `/tools/*/mcp_server_name` | string or null | `null` | shared |  | Exact mcpServers key of the live MCP for this entry; companion sync and check import match on it. Null for non-MCP transports. |
| `/tools/*/read_route` | group | off while absent | | | A direct read command used instead of an MCP; off while absent. |
| `/tools/*/read_route/kind` | string: `"direct_cli"` | required | shared |  | The route kind; direct_cli runs a command in the companion. |
| `/tools/*/read_route/command` | string | required | per-machine |  | The program to run. |
| `/tools/*/read_route/args` | array of string | required | shared |  | Arguments, relative to cwd. |
| `/tools/*/read_route/cwd` | string | required | shared |  | Working directory, named relative to the companion. |
| `/tools/*/read_route/runbook` | string | required | shared |  | The companion runbook section that explains the route and its limits. |
| `/tools/*/ban_risk` | string or null: `"low"`, `"medium"`, `"high"`, `null` | `null` | shared |  | Likelihood of an IP or account ban when this source is used against its target; null means not assessed. |
| `/tools/*/model_tier` | string or null: `"local-ok"`, `"frontier-required"`, `null` | `null` | shared |  | The model class sufficient to operate the source well; null means not assessed. |
| `/tools/*/deprecation_code` | string or null: `"D-404"`, `"D-PRICE"`, `"D-STALE"`, `"D-TOS"`, `"D-SUPERSEDED"`, `null` | `null` | shared |  | Why the owner stopped relying on this source; null means it is not deprecated. Companion sync prints the matching action. |
| `/tools/*/replacement_for` | string or null | `null` | shared |  | With deprecation_code D-SUPERSEDED, the slug that replaces this source; null otherwise. |
| `/tools/*/expires` | string or null | `null` | per-user |  | When the provider expires the credential: never, or a date with its reason; null means not recorded. |
| `/tools/*/rotate_after` | string or null | `null` | per-user |  | The owner's own rotation deadline, distinct from expires; null means not recorded. |
| `/tools/*/credential_ref` | string or null | `null` | per-machine |  | Where the source's own client keeps a credential file outside the companion secrets; market-intel never opens it. Null means the credential, if any, is secrets/sources/<slug>.env. Path: home. |
| `/tools/*/evidence_url` | string or null | `null` | shared |  | Public page backing the claims in notes, re-read by catalog sweeps; null means notes are unbacked. |
| `/tools/*/notes` | string or null | `null` | shared |  | Owner's note on plan limits and route choice for this source; never account details. Null means no note. |

- `/tools`: console.py --refresh copies each entry into the inventory snapshot, keyed by matrix_slug and by slug, so the four-state table can tell an installed source from a catalog-only one. Observations about a source (health, dated capability checks, repair notes) are DATA in the source-checks node, never here. Synthetic example: `[{"slug": "example-source", "installed": true, "matrix_slug": "example-source-mcp", "domain": "finance-markets", "tier": "freemium", "transport": "http", "mcp_server_name": "example", "expires": "never", "notes": "Free 100 requests a day; REST only."}]`.
- `/tools/*/slug`: Synthetic example: `"example-source"`.
- `/tools/*/installed`: Synthetic example: `true`.
- `/tools/*/matrix_slug`: Synthetic example: `"example-source-mcp"`.
- `/tools/*/matrix_origin`: Synthetic example: `"shopping-aggregator"`.
- `/tools/*/domain`: Synthetic example: `"finance-markets"`.
- `/tools/*/tier`: Synthetic example: `"freemium"`.
- `/tools/*/transport`: stdio, http and sse are MCP servers rendered from config/sources/<slug>/claude.json.template. rest is a credential used directly over HTTP, python-lib an installed Python library, cli a command-line client and brokerage a pay-per-query wrapper; these use an empty mcpServers template (reference/companion-config-spec.md section 2). Synthetic example: `"http"`.
- `/tools/*/mcp_server_name`: Synthetic example: `"example"`.
- `/tools/*/read_route/command`: Synthetic example: `"python"`.
- `/tools/*/read_route/args`: Synthetic example: `["config/helpers/example_read.py", "--query", "<QUERY>"]`.
- `/tools/*/read_route/cwd`: Synthetic example: `"example-companion"`.
- `/tools/*/read_route/runbook`: Synthetic example: `"notes/runbooks/example.md#read"`.
- `/tools/*/ban_risk`: Synthetic example: `"low"`.
- `/tools/*/model_tier`: Synthetic example: `"local-ok"`.
- `/tools/*/deprecation_code`: Synthetic example: `"D-SUPERSEDED"`.
- `/tools/*/replacement_for`: Synthetic example: `"example-successor"`.
- `/tools/*/expires`: Synthetic example: `"never"`, `"2031-01-02 (free tier hard cap)"`.
- `/tools/*/rotate_after`: Synthetic example: `"annual (hygiene rotation)"`.
- `/tools/*/credential_ref`: Synthetic example: `"~/.config/example/credentials.json"`.
- `/tools/*/evidence_url`: Synthetic example: `"https://example.com/pricing"`.
- `/tools/*/notes`: Synthetic example: `"Free 100 requests a day; REST only."`.
<!-- /generated:config-fields -->

## Assets

<!-- generated:config-assets -->
No assets are declared.
<!-- /generated:config-assets -->

## Secrets

<!-- generated:config-secrets -->
No secrets are declared.
<!-- /generated:config-secrets -->

## Environment

<!-- generated:config-env -->
| Variable | Type | Description |
|---|---|---|
| `MARKET_INTEL_HOST` | string | Host whose current-session evidence applies, codex or claude; host_capabilities.py refuses readiness without it. |
| `MARKET_INTEL_SESSION_ID` | string | Identifier of the active host session; capability evidence must name the same session. |
| `MARKET_INTEL_CAPABILITIES` | string | Path to the current-session capability evidence file (schema v1, see reference/host-capabilities.md); unset means every operation reports setup. |
| `MARKET_INTEL_C7_REVIEW` | string | Path to an operator review that human_review.py and verify_matrix.py match against exact public source content. |
| `CLAUDE_MACHINE_ID` | string | This machine's ledger lane name; incident_helper.py refuses to write a live-run row without it. |
| `CLAUDE_MACHINE_ROLE` | string | primary or secondary; read with CLAUDE_MACHINE_ID to name the ledger lane. |
<!-- /generated:config-env -->

## Versions

<!-- generated:config-versions -->
- Schema 1 (transform): Adopt config.schema.json: the root registry.json becomes config/registry.json holding configuration only; health, dated capability checks and repair observations move to data/registry-observations.json.
- Schema 2 (transform): Adopt layout.json: the companion follows one tree with a description on every node. Source setup and the owner's helpers move under config/, credentials under secrets/sources/, run observations to data/observations/, source observations to data/source-checks.json with evidence references rewritten, kept reports to data/reports/, evidence to data/evidence/, probe captures to data/probes/ and owner notes to notes/; caches and the inventory snapshot become machine-local. Each machine then runs config/migrations/0002_local.py for its ignored files.
<!-- /generated:config-versions -->
