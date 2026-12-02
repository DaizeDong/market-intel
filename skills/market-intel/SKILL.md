---
name: market-intel
description: "Use for COMMERCIAL data (X/Twitter, e-commerce, finance, SEO, social, news) via the right MCP. Triggers: market research, competitor analysis, X sentiment, SEO, trends."
allowed-tools: Read, Glob, Grep, Bash, Agent, Skill, WebSearch, WebFetch
---

# market-intel

Select commercial data sources, prove they work in this session, guide missing setup, and hold
the research to evidence rules. Retrieval, fan-out, verification and synthesis are delegated.

## Invariants

The reasons behind these rules, and the alternatives they reject, are in `PHILOSOPHY.md` at the
repository root.

1. **Own the seam, delegate the depth.** This skill triages sources and sets evidence rules. The
   heavy work goes to `deep-research`, `research-lit` or subagents; never re-implement those engines.
   It is one-shot: recurring watch belongs in a user-owned `/schedule` or `/loop` that calls it.
2. **Facts over recall.** A source is usable only after this session exposed, executed and
   authenticated the needed operation and got valid content. A number enters the report only with
   a citation a verifier fetched.
3. **No silent degradation.** Every unreachable tool, fallback route or missing dimension is an
   explicit gap beside the affected claim.
4. **Load on demand.** Read one domain shard and one tool card at a time; never a whole directory.
5. **Identity and money need consent.** Signup, OAuth or key capture happens per tool with the
   user's explicit yes; paid plans are never accepted on their behalf.

## Route First

- Single fact or quick query: plain web search; do not run this workflow.
- General web-only report: delegate to `deep-research` and exit.
- Academic literature: delegate to `research-lit` and exit.
- Needs a specialized commercial source (X data, real prices, market or on-chain feeds, SEO,
  social sentiment, leads): continue.

## Workflow

| Step | Do | Read When |
|---|---|---|
| 1 Triage | Match the topic to 1 to N domains and pick a scale | `reference/sources-index.md`, always |
| 2 Verify | Classify each needed source `available-now`, `setup` or `hard-gap` | `reference/host-capabilities.md`, for the evidence schema |
| 3 Select | Choose the best available source per domain; give non-blocking setup advice | `reference/domains/<domain>.md` per routed domain; `reference/tools/index.md` then one `tools/<slug>.md` |
| 4 Delegate | Fan out to `available-now` sources only; surface setup gaps | `reference/activation-recipes.md` for a gap's setup path |
| 5 Synthesize | Apply the guardrails below and write the report | `reference/report-template.md`, always |
| 6 Record | Log one observation per source used | `reference/fix-broken-tool.md` if a source is dead or changed |

### 1 Triage

Skip meta-domains (`mcp-ecosystem`); they feed refresh discovery only. A topic that maps to no real
domain goes back to Route First.

The common failure is under-calling. For any genuine research ask, default to `deep`.

| Scale | Domains | Tools per Domain | Query Angles per Tool | Stop |
|---|---|---|---|---|
| `scan` | 1 top | 1 top | 1 | fixed |
| `standard` | routed | 2 to 3 | 2 | fixed |
| `deep` (default) | all relevant | all available | 3+ | cross-checked to 2+ independent sources |
| `exhaustive` | all relevant | all available | until saturated | new calls add no new facts |

The user may override with `{domains, tools_per_domain, queries_per_tool, stop}`. At `deep` and
`exhaustive`: call every available tool in a routed domain (an unreachable one is a gap, never a
silent skip), saturate rather than stop at a count, and report `tools invoked / tools available`
per domain and in total. A hard ceiling of about 40 tool calls or 6 rounds guards against runaway;
past it, report the uncovered remainder as a gap. Raising it is a stated choice.

### 2 Verify

Inspect the tools this Claude or Codex session exposes, then check execution, authentication and
content for the exact operation. A subprocess listing, saved label, plugin setting, CLI path or
installed library proves discovery only; HTTP success does not prove valid content. Evidence needs
host, session, source, operation, timestamp and method; its TTL is 900 seconds with 60 seconds of
future skew. A newer auth failure defeats an older success; missing or stale proof means `setup`.
Neither host's listing proves the other's exposure. Companion inventory guides setup but never
grants readiness. For model work use installed `llmcall` with its defaults.

### 3 Select

Prefer the free browser route ④ (a verified logged-in session plus open-source repos, see
`reference/domains/browser-automation.md`) over paid ① or ② when it fits; pay for history the browser cannot
backfill, scale or supported access. Official and resale APIs still carry scopes, platform rules
and rate limits; most platform scraping violates that platform's terms, so heavy or write work uses
throwaway accounts. Prefer HTTP-transport MCPs on Windows.

When a needed source is missing, say which source would deepen which part of the topic, its cost
(`reference/pricing-install.md`) and its setup path, then continue on an evidenced fallback. Never
block on install. First-time setup follows `CONFIG.md` at the repository root; companion selection
and credential storage follow `reference/companion-config-repo.md`; read `reference/install-guide.md` before handling any key.
Four rules hold even without it: never snapshot a page that shows a key, never `claude mcp add` a
secret-bearing MCP, never print a key (length only), and never rotate a key for the user.

### 4 Delegate

Hand `available-now` sources and sub-questions to the harness: subagents (each told to load its
MCP through ToolSearch first), `deep-research` for the web portion, or `research-lit`'s `sources:`
routing. Every subagent returns a capped evidence unit:
`{status: ok|partial|empty|failed, claims: [{claim, source_url, quote, source_tier, date, confidence}], coverage_notes}`.
Above about 5 workers, add combiners (each merges 3 to 4) so the main context never holds raw
reports. For each relevant `setup` or theme-critical `hard-gap` tool, emit the one-line "configure
for deeper data" suggestion whose wording `report-template.md` owns.

### 5 Synthesize: Guardrails

1. **Citation check.** An independent verifier fetches each cited URL and confirms the value
   verbatim: `✓verified / ⚠unverifiable / ✗dead`. Drop dead; demote quote-less numbers.
2. **Two independent sources for decision-grade claims.** Syndicated copies of one origin count
   once. Confidence: high = 2+ independent L1/L2 and verified; medium = 2 including secondary, or 1
   primary; low = otherwise.
3. **Tiers.** L1 first-party, L2 independent, L3 interested party, L4 UGC, L5 fallback web or model
   inference. L3 alone never supports a performance or profit claim.
4. **Fallbacks are labeled.** "⚠ intended source unavailable, based on [L?] fallback, reliability
   reduced."
5. **Volatile data is dated.** `[fetched YYYY-MM-DD | published ____]`; unknown publish date reads
   "date unknown, treat as stale". The report states its snapshot date.
6. **Disconfirmation.** A dedicated reverse-search (scam, failure, loss, banned, risk, regulation)
   feeds a "Risks and counter-evidence" section, plus execution friction for arbitrage. Empty means
   "actively reverse-searched, none found, not proof of no risk".
7. **Conflicts are shown, not averaged.** A disagreement matrix; each key claim is `confirmed /
   disputed / unresolved`.
8. **Failures are gaps.** A failed or empty subagent gets one rewritten retry, then lands in "Not
   covered / insufficient data".

The report follows `reference/report-template.md`.

### 6 Record

Log one observation per source used:
`python skills/market-intel/scripts/incident_helper.py --slug <slug> --outcome <outcome> --detail "<what happened>" --domain <domain> --d-code none --apply`
and answer `y` at step 1. It writes this machine's lane below the PRIVATE companion's DATA
directory and fails when `CLAUDE_MACHINE_ID` or the companion is missing; then keep the
observations in the reply until storage is ready. Never write the ledger by hand or into this repo.
Outcomes are defined in `reference/live-run-schema.json`; `reference/live-runs.jsonl.example` is a
synthetic sample.

## Maintenance

When asked to "refresh the market-intel source matrix" or "刷新工具库", follow
`reference/refresh-protocol.md`. Its scripts in `scripts/` never run on the research path.
