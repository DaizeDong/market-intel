# Companion Templates and Credentials

The configuration market-intel reads (the source registry, its discovery and its versions) is
defined by [config.schema.json](../../../config.schema.json) and documented in the generated
[CONFIG.md](../../../CONFIG.md); every companion path is a node of
[layout.json](../../../layout.json). This file covers the per-source files a
schema cannot describe one by one: the `config/sources/<slug>/` templates, the `secrets/sources/` values, the
companion's apply contract, inventory evidence and the catalog's per-tool naming. The
GitHub-side lockdown (visibility, Actions, Apps, Copilot training opt-out) is in
[companion-config-hardening.md](companion-config-hardening.md); run that checklist before
committing the first secret.

## 1. Layout Beside the Registry

```
<companion>/
├── config/
│   ├── registry.json           # the schema document (CONFIG.md)
│   ├── sources/<slug>/         # per configured slug (§2)
│   │   ├── claude.json.template
│   │   ├── env.template
│   │   └── README.md           # recommended
│   └── helpers/                # the owner's setup and probe scripts (§4)
├── secrets/sources/<slug>.env  # values, ignored by Git (§3)
├── data/                       # DATA (DATA.md), including source-checks.json
└── notes/                      # the owner's runbooks, never read by the skill
```

[layout.json](../../../layout.json) declares each of these as a node; DATA.md shows the full tree.

## 2. Per-Tool Directory: `config/sources/<slug>/`

When `config/sources/<slug>/` exists, it MUST contain at minimum:

| File | Status | Purpose |
|---|---|---|
| `claude.json.template` | REQUIRED | MCP configuration, or an empty `mcpServers` map for a non-MCP transport. See §2.1. |
| `env.template` | REQUIRED | KEY=VALUE skeleton documenting required env vars. See §2.2. |
| `README.md` | RECOMMENDED | Human-readable doc with tier, register URL, rotation history. Free-form. |
| `manifest.json` | OPTIONAL (future) | Structured per-tool metadata. Spec reserved for v2; not yet defined. |

### 2.1 `claude.json.template` Format

A standalone JSON document containing an `mcpServers` partial. Two valid shapes:

**Shape A (preferred): top-level `mcpServers` wrapper.**
```json
{
  "mcpServers": {
    "<server-name>": {
      "type": "stdio",
      "command": "uvx",
      "args": ["<pypi-package>"],
      "env": {
        "<UPPER_SNAKE_NAME>": "<UPPER_SNAKE_NAME>"   // placeholder, see below
      }
    }
  }
}
```

**Shape B (compact): top-level keys are MCP server names.**
```json
{
  "<server-name>": { "type": "stdio", "command": "uvx", "args": ["..."] }
}
```

Skills implementing apply-like behavior MUST accept both shapes; tooling SHOULD emit Shape A.
For `rest`, `python-lib` and any `brokerage` entry without an MCP endpoint, the required template
uses Shape A with an empty `mcpServers` object. It declares that there is no server to activate.
Apply tooling MUST skip MCP creation for these entries; their actual API/library operation
needs separate verification. Verify that the selected companion implements this behavior
before applying it; otherwise retain a setup gap. `verify_config.py` checks that each installed
source has both templates and that `claude.json.template` holds an `mcpServers` object; it does not
prove apply support.

**Placeholder syntax**: a token of the form `<NAME>` where `NAME` matches `[A-Z][A-Z0-9_]*`
(UPPER_SNAKE_CASE) is a placeholder for substitution from `secrets/sources/<slug>.env`. A placeholder
MUST resolve to a value at apply time; if any placeholder is missing its value, apply MUST
fail loudly and refuse to write the resulting JSON.

**Transport-specific shapes:**

| transport | required keys | example |
|---|---|---|
| stdio | `type: "stdio"`, `command`, `args[]`, optional `env` | `{"type":"stdio","command":"uvx","args":["mcp-hn"]}` |
| http | `type: "http"`, `url`, optional `headers` | `{"type":"http","url":"https://mcp.apify.com","headers":{"Authorization":"Bearer <APIFY_API_TOKEN>"}}` |
| sse | `type: "sse"`, `url` | `{"type":"sse","url":"https://mcp.api.coingecko.com/sse"}` |
| http (token-in-URL) | `type: "http"`, `url` (with `<TOKEN>` placeholder in querystring) | `{"type":"http","url":"https://mcp.brightdata.com/mcp?token=<BRIGHTDATA_TOKEN>"}` |

### 2.2 `env.template` Format

Plain `KEY=VALUE` lines, one per env var the tool needs. Values MUST be empty (the template
documents the variable names; real values go in `secrets/sources/<slug>.env`).

```bash
# <tool name> — register at <provider URL>
# Brief notes about each variable, optional

REQUIRED_VAR_1=
REQUIRED_VAR_2=
```

**MUST**: UTF-8 **without BOM**. PowerShell 5's `Set-Content -Encoding UTF8` writes BOM and
breaks parsers; tooling that writes env files MUST use BOM-less UTF-8.

**MUST**: keys use UPPER_SNAKE_CASE. Keys substituted into MCP configuration MUST
match the placeholder names in `claude.json.template`. Non-MCP entries MAY document
transport-specific env keys even though their empty `mcpServers` template has no
placeholders; verify how the selected API/library consumer loads those keys.

For tools with no env vars, `env.template` SHOULD still exist as a one-line marker:

```bash
# <slug> — no env vars required (free, no key)
```

### 2.3 `README.md` Format (Recommended)

Free-form markdown. RECOMMENDED sections (skills may scan for these but MUST handle their
absence):

- `## What it provides`, 2-5 bullets on capabilities.
- `## Tier`, pricing tier + rate limits.
- `## Register`, provider's signup URL.
- `## Reinstall on a new machine`, typically just `python3 config/helpers/apply.py --tool <slug>`.

Per-account identifying info (email, username, phone, account IDs) MUST NOT appear in this
README; that information belongs in the companion's private credential storage under
the selected Mode A or Mode B policy: `secrets/_account-info.env`, or vault records when
Mode B uses a vault projection (see §3.1 and §3.3).

## 3. The `secrets/` Directory

### 3.1 File Naming

| File | Status | Purpose |
|---|---|---|
| `secrets/sources/<slug>.env` | OPTIONAL per slug | Real env values for `config/sources/<slug>/`; versioned in Mode A, gitignored in Mode B. |
| `secrets/_account-info.env` | OPTIONAL | Cross-service metadata (default email/username/auth-method preference, per-service registration log). Leading underscore = "not-a-tool". Under a vault projection this metadata stays in vault records and no `_`-prefixed file is projected. |

### 3.2 File Format

UTF-8 **without BOM**. Plain `KEY=VALUE` lines. Values:
- MAY contain any characters except newline (use `\n` if needed, though tooling typically
  doesn't support that).
- SHOULD NOT be quoted (consumers expecting plain bash `.env` semantics).
- MAY use forward slashes for filesystem paths on Windows (avoid backslash JSON escape
  issues when values are substituted into `claude.json.template`).

### 3.3 Storage Modes (Mode A and Mode B)

The spec recognizes **two valid storage modes**. Either is conformant; pick based on
threat model.

#### Mode A, Committed to the Private Repository

- `secrets/sources/*.env` is **committed** alongside templates.
- **Pros**: single source of truth; `git clone` + `apply.py` is the full new-machine
  bootstrap; git history is the backup.
- **Cons**: GitHub data-breach / OAuth-token compromise / accidental-public-flip / forking
  by a collaborator all expose the keys. GitHub Secret Scanning Partnership scans private
  repos too, partner providers (OpenAI `sk-`, Anthropic `sk-ant-`, AWS `AKIA`, Stripe
  `sk_live_`, GitHub `ghp_`, Slack `xox`, etc.) are notified on detection and may
  **auto-revoke** the key.
- **When appropriate**: the operator has chosen credential versioning in a verified
  PRIVATE repository and its supported tooling follows that policy. Check current
  provider and Git-host behavior; a token prefix alone does not prove auto-revocation.

#### Mode B, Ignored by Git with an Out-of-Band Backup

- `secrets/sources/*.env` is **gitignored**; real values backed up via cloud-storage sync, encrypted
  USB, or a dedicated secret-management tool.
- **Pros**: keys never enter git; no GitHub exposure surface; safe to add collaborators.
- **Cons**: bootstrap is two-step (`git clone` + restore).
- **Vault projection (a Mode B variant)**: the values live in an encrypted credential
  vault kept outside the companion, and each `secrets/sources/<slug>.env` is a generated,
  gitignored plaintext projection of one vault target (a `materialize` step per tool).
  The projection is disposable: regenerate it, never edit, commit or hand-copy it.
  Writers (the companion's key-capture script and `config-bridge.py --register`) store
  the value in the vault and then regenerate the projection; without the vault, its
  key or its tool they fail and write nothing anywhere else. Readers that find a
  projection missing report the regeneration command and must not restore plaintext
  from Git history or another machine. The same Mode B ignore patterns apply.
- **Ignore rules under Mode B**: the companion `.gitignore` is generated from
  [layout.json](../../../layout.json) (skill-smith `companion_readme.py`); it ignores
  `secrets/sources/`, `secrets/sessions/` and `secrets/snapshots/`. Do not edit it by hand.

#### Which Mode Applies

The reference companion deployment declares Mode B with a vault projection (since
2026-10-12; it used Mode A from its v0.5.0 until then). Plaintext committed under
Mode A remains in that repository's history; switching modes does not remove it, so a
key exposed there stays exposed until it is rotated at the provider.

The generated `.gitignore` keeps `secrets/sources/` out of Git, and
`verify_config.py` checks that it stays ignored. Neither proves PRIVATE
visibility, credential backup durability or host readiness; verify those separately before
writing credentials or applying configuration.

### 3.4 Backup

- **Mode A**: git is the backup (pushing to a private remote covers durability).
- **Mode B**: backup mechanism is the user's choice. `config/helpers/backup-secrets.sh` +
  `config/helpers/restore-from-onedrive.sh` are conventional helpers but not required.
- **Mode B with a vault projection**: the vault and its key are the backup; projections
  are regenerated after restore and are never backed up as plaintext. Recovery needs
  the companion, the vault and the vault key.

## 4. The Apply Contract

A conforming companion repo SHOULD ship a script (canonically `config/helpers/apply.py`) that:

| MUST | The script |
|---|---|
| **Idempotency** | be idempotent: re-runs produce the same `~/.claude.json` content. |
| **No-echo** | NEVER print secret values to stdout/stderr. Log length-only summaries. |
| **Fail-loud** | refuse to write when a `claude.json.template` placeholder has no matching `secrets/sources/<slug>.env` value. |
| **Backup** | back up the existing `~/.claude.json` before writing. |
| **Merge semantics** | merge each tool's rendered snippet into `~/.claude.json`'s `mcpServers` section without touching other top-level fields. |
| **Atomic write** | write via a temp file + atomic rename. |

Check the selected companion's `apply.py` against this contract, including the
non-MCP behavior in §2.1, before applying configuration. A doctor result alone
does not establish apply conformance.

## 5. Inventory Checks and Current-Operation Verification

A companion MAY ship installation diagnostics such as `scripts/verify.sh`. Its
inventory observations MUST retain their source, scope and timestamp. A subprocess
listing, import or transport handshake MUST NOT be relabeled as current selected
operation readiness. Commands that could print credentials require a supported
no-echo inspection mechanism; masking after disclosure is insufficient.

Current readiness MUST come from the active host/session with exact source and
capability attribution, successful execution, valid authentication and usable
response content, as defined by `host-capabilities.md`. Record this evidence in
PRIVATE DATA. Unknown tools in the active host need not be added to the
companion before they can be examined; missing inventory is a configuration gap,
not proof of unsupported capability.

## 6. Catalog Card Naming

The matrix-side slug is the **pure
tool name** (kebab-case, no owner prefix) when it is unambiguous. Owner prefix is added ONLY
when a same-name tool already exists from a different owner (e.g. `discord-mcp.md` already exists
for elyxlz's version → SaseQ's version must be filed as `saseq-discord-mcp.md`). One-off OSS
catalog forks like `sickn33/antigravity-awesome-skills` get the pure tool name
(`antigravity-awesome-skills.md`) since "antigravity" is already a unique brand. Examples:
- `arctic_shift.md` not `arthurheitmann-arctic-shift.md` (unique brand)
- `saseq-discord-mcp.md` (owner needed, `discord-mcp.md` already taken)
- `antigravity-awesome-skills.md` not `sickn33-antigravity-awesome-skills.md` (unique brand)

## 7. Skill-Side `tools/<slug>.md` Core and Auto Split

This is a **skill-repo doctrine**, not part of the companion-config contract, but the
companion spec documents it so consumers (sync-check, future generators) can rely on it.

**Problem.** Once the upstream MCP registry (`registry.modelcontextprotocol.io`) and
similar surfaces mature in Q3-Q4 2026, ~30-50% of each `tools/<slug>.md` (install
command, env vars, basic usage shape, current pricing) becomes mechanically derivable
from upstream metadata. Maintaining it by hand turns that fraction into **mirror
negative-value**: maintenance cost without judgment value.

**Convention.** A skill MAY split per-tool docs into two siblings:

| File | Contents | Lifecycle |
|---|---|---|
| `tools/<slug>.md` (core) | Header bullets · "When to pick" decision rule · 踩坑 · failure signals · fallback · `## Last verified` | Hand-authored. **This is the matrix's irreplaceable value.** |
| `tools/<slug>.auto.md` (auto) | Cost snapshot · install command · auth/keys · usage call shape | Hand-authored today; **regenerable** from upstream metadata once registry matures. |

**Constraints:**
1. `<slug>.md` is REQUIRED (sync-check looks for this filename for matrix membership).
   `<slug>.auto.md` is OPTIONAL, its absence means "all content stayed in core".
2. The two files MUST cross-reference each other in a short blockquote at the top.
3. `<slug>.auto.md` is the only file generators may overwrite. `<slug>.md` is never
   touched by automation.
4. The refresh-protocol's `## Last verified` lives in core.md only, re-verifying the
   auto.md sections (price, command) is the auto-regeneration's job, not the
   reviewer's STALE gate.

**Reference prototypes (v0.17.0):** `apify.md` + `apify.auto.md` (HTTP MCP),
`polygon.md` + `polygon.auto.md` (REST). Migrate other `tools/<slug>.md` files to this
shape only when a generator exists for their `.auto.md`.

**Migration is NOT a P0**, only split a tool's doc when the auto.md content is
substantial (≥10 lines) AND there's a clear matrix-judgment / mechanical-fact divide.
Tiny tool docs stay as a single `<slug>.md`.
