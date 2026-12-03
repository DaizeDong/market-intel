# market-intel

<!-- generated:languages -->
[English](README.md) | **简体中文**
<!-- /generated:languages -->

为商业调研问题挑对专门的数据源，先在当前会话里确认它真能用，再按证据规则把报告写扎实。

<!-- generated:badges -->
[![Claude Code: Skill](https://img.shields.io/badge/Claude%20Code-Skill-D97757)](https://docs.claude.com/en/docs/claude-code/skills)
[![Version: v1.2.0](https://img.shields.io/badge/Version-v1.2.0-blue)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![Config Schema: v1](https://img.shields.io/badge/Config%20Schema-v1-informational)](CONFIG.md)
[![Built with: skill-smith](https://img.shields.io/badge/Built%20with-skill--smith-blueviolet)](https://github.com/DaizeDong/skill-smith)
<!-- /generated:badges -->

## 这是什么

market-intel 是一个 Claude Code skill，处理那些要靠专门数据才答得了的商业问题：X/Twitter 内容、真实价格和历史价、行情与链上数据、SEO 指标、社交舆情、B2B 线索。它先把题目对到 15 个数据领域里，逐个确认选中的数据源在当前 Claude 或 Codex 会话里确实返回有效内容，没接通的给出配置建议，然后把检索和综合交给 `deep-research`、`research-lit` 或子 agent。报告里的引用都核实过，标明来源分级，要求独立印证，列出反面证据，缺口也写清楚。

背后是一张整理好的数据源矩阵（[sources-index](skills/market-intel/reference/sources-index.md)，每个领域一个分片），外加每个工具一张用法卡（[tools/index](skills/market-intel/reference/tools/index.md)）。工作流程和不变量写在 [SKILL.md](skills/market-intel/SKILL.md)。

它不是搜索引擎，不是爬虫，也不做持续监控。查单个事实或写一般的网络调研报告，用普通搜索或 `deep-research`；学术文献用 `research-lit`；个人购物比价交给姊妹 skill [shopping-aggregator](https://github.com/DaizeDong/shopping-aggregator)。

## 安装

<!-- generated:install -->
```text
/plugin install github:DaizeDong/market-intel
```
<!-- /generated:install -->

从源码检出使用：

```bash
git clone https://github.com/DaizeDong/market-intel.git
cd market-intel && python -m pip install -r requirements.txt
```

说「market research」「competitor analysis」「X sentiment」「SEO intel」「市场调研」或「竞品分析」这类话就会触发。要更新数据源目录，说「refresh the market-intel source matrix」。

配置、凭据和真实运行记录放在单独的私有伴生仓里，由 `MARKET_INTEL_CONFIG` 指定；配置方法见 [CONFIG.md](CONFIG.md)（英文），运行数据的目录结构见 [DATA.md](DATA.md)（英文）。没有伴生仓时，调研照样能用宿主提供的工具来做，只是需要写入的步骤会直接报错，不会退回写进本仓库。

## 局限

- 覆盖面取决于当前会话里接上并验证过的数据源；用了替代来源的地方，报告会标出来。
- 目录里的条目、价格和政策会在两次刷新之间过时，刷新只在你要求时才跑。要靠某个价格做决定，先去官网核对。
- `skills/market-intel/scripts/verify_matrix.py` 只检查目录结构和 GitHub 上的事实，不检查某个数据源能不能完成某项具体操作。

## 文档

<!-- generated:docs -->
- [CONFIG.md](CONFIG.md)（英文）
- [DATA.md](DATA.md)（英文）
- [PHILOSOPHY.md](PHILOSOPHY.md)（英文）
- [ROADMAP.md](ROADMAP.md)（英文）
<!-- /generated:docs -->

## 致谢与引用

本仓库用 [skill-smith](https://github.com/DaizeDong/skill-smith)（MIT）构建，market-intel 使用自己的 [LICENSE](LICENSE)。引用 market-intel 请用 [CITATION.cff](CITATION.cff)（GitHub 上的 "Cite this repository"）。

## 许可

MIT，见 [LICENSE](LICENSE)。
