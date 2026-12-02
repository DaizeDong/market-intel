# market-intel Design Philosophy

market-intel optimizes for commercial research whose sources are the right ones and whose claims
can be checked. Most bad market research goes wrong at source selection: a general web search
stands in for trade history, platform data or an authenticated feed, and the report never says so.
The skill exists to pick the specialized source, prove it works now, and make every gap visible.

## What It Will Not Trade Away

- A source counts as usable only after this session executed the needed operation and got valid
  content. Configuration, a listing or an installed library is never enough.
- Every fallback, unreachable tool and missing dimension is stated beside the claim it affects.
- Signup, OAuth, key capture and paid plans need the user's explicit yes, tool by tool.
- Real runtime output lives only in the PRIVATE companion, never in this repository.

## Boundaries

market-intel owns three things: triage of a commercial topic into data domains, source selection
with setup advice, and the evidence rules a report must meet. Retrieval, fan-out, verification and
synthesis belong to `deep-research`, `research-lit` or subagents. It is one-shot: recurring watch
belongs to a user-owned `/schedule` or `/loop` that calls it. Single-fact lookups, general web
reports and academic literature are routed away, and consumer price comparison goes to the sister
skill shopping-aggregator.

## Principles

### Fix the Framing, Not the Symptom

When a selection goes wrong repeatedly, change the rule that produced it. The first source survey
favored paid APIs because its route taxonomy treated browser automation as a last resort; the fix
made the logged-in browser route ④ a first-class option, preferred over paid ① and ② when it
returns the needed data, across every domain. Rejected alternative: adding a few free tools to an
unchanged list, which keeps the bias everywhere the list was not touched. Every change to this skill
faces the same question: does it fix the framing, or patch a symptom?

### Delegate the Depth, Own the Seam

The skill keeps only source triage, setup guidance and evidence rules, and hands the heavy work to
the research engines the host already has. This keeps maintenance small and avoids trigger
conflicts as those engines change. Rejected alternative: a second full research engine inside this
skill, which an early adversarial review turned down because it would duplicate existing workflows
and compete with their triggers. The catalog scripts in `skills/market-intel/scripts/` therefore run
during refreshes and setup, never during triage, selection or synthesis; the one script on the
research path is the step 6 recorder, which only appends an observation to the companion.

### Facts Over Recall

A star count, price or capability enters the catalog only from direct evidence such as a `gh api`
response or the official pricing page with its fetch date, and a number enters a report only with
a citation a verifier fetched. A remembered value can look right and be wrong, so unverified values
stay marked unverified. Rejected alternative: trusting the model's recall and correcting errors
when users notice, which leaves the reader unable to tell checked values from guesses.

### No Silent Degradation

A report that looks complete while missing a dimension stops the reader from judging its
conclusion. So an unavailable source becomes a labeled fallback with its reliability stated, a
failed subagent becomes a listed gap, and conflicting sources are shown side by side instead of
averaged. Rejected alternative: quietly filling gaps from the web, which reads better and misleads.

### Monotonic Catalog Evolution

The catalog only moves forward under evidence. A refresh is an incremental diff; a removal needs a
death code with evidence and leaves a `⚠ Avoid` tombstone instead of deleting the row;
`last_verified` dates never move backwards; `scripts/verify_matrix.py` checks the mechanical rules
before a refresh lands. These rules live in the refresh protocol and apply to every manual refresh.
Rejected alternative: free rewrites of the matrix, which let fabricated entries and silent deletions
in unnoticed. The checks catch defined regressions only; they do not prove a recommendation is
better or that a provider works today.

### Load on Demand

SKILL.md loads on every use, so it holds the rules and their order; domain shards, tool cards and
setup guides load only for the step that needs them, one at a time. Before a passage moves out of
SKILL.md, the skill must stay correct without it. Rejected alternative: one large instruction file,
which raises the cost of every run and lets copies of the same rule drift apart.
