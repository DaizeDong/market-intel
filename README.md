# market-intel

<!-- generated:languages -->
**English** | [简体中文](README_CN.md)
<!-- /generated:languages -->

Pick the right specialized source for a commercial research question, prove it works in this
session, and hold the report to evidence rules.

<!-- generated:badges -->
[![Claude Code: Skill](https://img.shields.io/badge/Claude%20Code-Skill-D97757)](https://docs.claude.com/en/docs/claude-code/skills)
[![Version: v1.3.2](https://img.shields.io/badge/Version-v1.3.2-blue)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![Config Schema: v2](https://img.shields.io/badge/Config%20Schema-v2-informational)](CONFIG.md)
[![Built with: skill-smith](https://img.shields.io/badge/Built%20with-skill--smith-blueviolet)](https://github.com/DaizeDong/skill-smith)
<!-- /generated:badges -->

## What It Is

market-intel is a Claude Code skill for commercial questions that need specialized data: X/Twitter
content, real prices and price history, market and on-chain feeds, SEO metrics, social sentiment or
B2B leads. It maps a topic to 15 data domains, checks that each chosen source actually returns
valid content in the active Claude or Codex session, suggests setup for the ones that do not, and
then hands retrieval and synthesis to `deep-research`, `research-lit` or subagents. Reports carry
verified citations, source tiers, independent corroboration, counter-evidence and explicit gaps.

Behind it sit a curated source matrix ([sources-index](skills/market-intel/reference/sources-index.md)
and one shard per domain) and a how-to card per tool
([tools/index](skills/market-intel/reference/tools/index.md)). The workflow and its invariants are in
[SKILL.md](skills/market-intel/SKILL.md).

It is not a search engine, a scraper or a monitoring service. Single-fact lookups and general web
reports go to plain search or `deep-research`, academic literature to `research-lit`, and consumer
price comparison to the sister skill
[shopping-aggregator](https://github.com/DaizeDong/shopping-aggregator).

## Install

<!-- generated:install -->
```text
/plugin install github:DaizeDong/market-intel
```
<!-- /generated:install -->

For a source checkout:

```bash
git clone https://github.com/DaizeDong/market-intel.git
cd market-intel && python -m pip install -r requirements.txt
```

It triggers on phrases such as "market research", "competitor analysis", "X sentiment", "SEO
intel", "市场调研" or "竞品分析". Say "refresh the market-intel source matrix" to update the catalog.

Configuration, credentials and real-run records live in a separate PRIVATE companion repository,
selected by `MARKET_INTEL_CONFIG`; setup is in [CONFIG.md](CONFIG.md) and the runtime data layout
in [DATA.md](DATA.md). Without a companion, research still works with
the tools the host exposes; writers fail instead of writing here.

## Limits

- Coverage is only as good as the sources connected and verified in the current session; fallbacks
  are labeled in the report.
- Catalog entries, prices and policies go stale between refreshes, which run on request. Verify a
  price on the official site before relying on it.
- `skills/market-intel/scripts/verify_matrix.py` checks catalog structure and GitHub facts, not whether a source works
  for a given operation.

## Documentation

<!-- generated:docs -->
- [CONFIG.md](CONFIG.md)
- [DATA.md](DATA.md)
- [PHILOSOPHY.md](PHILOSOPHY.md)
- [ROADMAP.md](ROADMAP.md)
<!-- /generated:docs -->

## Acknowledgements and Citation

Built with [skill-smith](https://github.com/DaizeDong/skill-smith) (MIT); market-intel keeps its own [LICENSE](LICENSE). To cite market-intel, use [CITATION.cff](CITATION.cff) ("Cite this repository" on GitHub).

## License

MIT, see [LICENSE](LICENSE).
