# Configuration

market-intel reads per-user state (the installed-tool registry, per-tool templates and credentials)
from a separate PRIVATE companion repository. Nothing configurable lives in this repository.
Research works without a companion, using whatever tools the host exposes; the companion is needed
to keep an inventory, store credentials and record real runs.

The machine-readable settings contract is [config.contract.json](config.contract.json): the
selector variables, their precedence, the required registry fields, the initializer and the doctor.
The registry and template formats are specified in
[companion-config-spec.md](skills/market-intel/reference/companion-config-spec.md), and how the
companion is located and validated is in the
[companion guide](skills/market-intel/reference/companion-config-repo.md#locate-and-validate-the-companion).
Run the commands below from the root of a full checkout of this repository.

## First-Time Setup

1. Create the companion repository and make it PRIVATE before anything real goes in; the
   [hardening runbook](skills/market-intel/reference/companion-config-hardening.md) covers the
   GitHub side.
2. Stamp an empty configuration skeleton into it:
   `python skills/market-intel/scripts/init_config.py --out <companion dir>`. It writes
   `registry.json` with an empty `tools` list, `tools/`, `secrets/` with a storage-mode declaration,
   and `.gitignore` patterns. It supports Mode B only and refuses `--mode A`.
3. Point the skill at it with `MARKET_INTEL_CONFIG=<companion dir>`, unless the companion is a
   sibling checkout named `market-intel-config`, which is found without a variable.
4. Add at least one tool: a `tools[]` entry with a unique kebab-case `slug` and `installed: true`,
   plus `tools/<slug>/claude.json.template` (an `mcpServers` object) and `tools/<slug>/env.template`.
   An empty registry is valid but reports NOT READY.
5. Check it: `python skills/market-intel/scripts/verify_config.py` prints PASS or FAIL per check and
   names what is missing. It checks configuration shape only, not provider authentication or
   whether an operation works; that is verified in the session that uses the tool.
6. Before the first real run, create the companion's `data/` directory; see [DATA.md](DATA.md).

Credentials follow the companion's declared storage mode, described in the
[credential storage policy](skills/market-intel/reference/companion-config-repo.md#credential-storage-policy).
Keep values out of command arguments, terminal output and public examples.

## Switching Configurations

Each companion is self-contained, so switching is one variable. Point `MARKET_INTEL_CONFIG` at
another companion and clear `MARKET_INTEL_DATA_DIR` or set it to that companion's `data/`:

```bash
export MARKET_INTEL_CONFIG=~/configs/work       # config A
export MARKET_INTEL_CONFIG=~/configs/personal   # config B, same skill, different state
```

Run `verify_config.py` after each switch; `--config-dir <dir>` checks one companion in isolation
from inherited selectors.

## Model Adapter

`incident_helper.py` drafts incident notes with the operator's separately installed `llmcall`
package and inherits its routing, model and timeout policy; `requirements.txt` does not depend on
it. Install it into the same Python environment and check the interface with
`python skills/market-intel/scripts/model_adapter.py --check`. A missing or incompatible import
reports `UNINITIALIZED` and exits 3 before any input is read; the check makes no model request.
