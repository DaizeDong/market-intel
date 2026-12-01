# market-intel

从 15 个数据方向中为商业调研选择专业来源，核验当前可用性，并把检索与综合交给已有调研流程。

[![Claude Code Skill](https://img.shields.io/badge/Claude%20Code-Skill-orange?style=flat)](https://docs.anthropic.com/en/docs/claude-code)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![源矩阵](https://img.shields.io/badge/%E6%BA%90%E7%9F%A9%E9%98%B5-15%20%E4%B8%AA%E6%96%B9%E5%90%91-green?style=flat)](skills/market-intel/reference/sources-index.md)
[![工具文档](https://img.shields.io/badge/%E5%B7%A5%E5%85%B7%E6%96%87%E6%A1%A3-%E9%80%90%E5%B7%A5%E5%85%B7%E6%93%8D%E4%BD%9C-green?style=flat)](skills/market-intel/reference/tools/index.md)
[![语言](https://img.shields.io/badge/%E8%AF%AD%E8%A8%80-EN%20%2F%20CN-blue?style=flat)](#语言)
[![Roadmap](https://img.shields.io/badge/Roadmap-v0.30.0-purple?style=flat)](ROADMAP.md)
[![Built with skill-smith](https://img.shields.io/badge/Built%20with-skill--smith-blueviolet?style=flat)](https://github.com/DaizeDong/skill-smith)

[English](README.md) | [中文版](README_CN.md)

---

## 设计理念

商业调研常在选源时就出了问题：普通搜索结果无法替代所需的交易历史、平台数据或鉴权操作。
工具负责分诊、安装指引和证据要求，检索与综合交给已有调研引擎。浏览器访问与官方 API 等来源并列，
但是否可用，必须在当前会话中核验。

这样可以减少重复维护，代价是覆盖范围取决于宿主、权限和数据源的实际行为。
配置存在、发现工具、调用成功、内容可用是四种不同证据，缺哪一层就明确记录设置需求或覆盖缺口。
只浏览目录无需在线探测；采集当前机器清单需要显式执行，结果只写入 PRIVATE 伴生仓。

矩阵修改需要通过已声明规则的确定性检查，并保留来源证据。这些检查能拦住已定义的退化，
不能证明每条推荐都更好，也不能证明服务商此刻可用。刷新现已改为手动启动，日期和覆盖范围必须留给读者判断。

选源、委托、证据、更新检查和按需加载的七条原则见 [PHILOSOPHY.md](PHILOSOPHY.md)。

---

## 适用范围

商业问题需要 X/推特内容、亚马逊历史价、链上数据、SEO 指标、社媒舆情或 B2B 潜客等
专业数据时，使用 market-intel。它负责三部分工作：

1. **分诊：** 把课题映射到 15 个数据方向中的 1 到 N 个。
2. **选源与配置：** 在当前 Claude 或 Codex 会话中核验选定操作的开放状态、执行、鉴权和内容。
   缺少配置时，查阅[逐工具文档](skills/market-intel/reference/tools/index.md)。
3. **证据要求：** 回验引用、标注源等级、寻找独立印证和反方证据，列明冲突与覆盖缺口。

检索、并行子任务和综合使用当前可用的 `deep-research` 或 `research-lit` 流程。
通用网页和学术问题的路由见[如何触发](#如何触发)。

---

## 安装

```
/plugin install github:DaizeDong/market-intel
```

或手动克隆：

```bash
git clone https://github.com/DaizeDong/market-intel.git ~/.claude/plugins/market-intel
```

在检出的工具仓中运行 `python -m pip install -r requirements.txt`，安装 Python 维护命令的依赖；
目录浏览、数据采集和确定性检查无需模型适配包。
可选的事故说明和变更记录起草工具使用当前安装的 `llmcall`，配置步骤见[模型适配器说明](CONFIG.md#model-adapter)。

---

## 配置

运行维护命令前，先找到完整的工具检出目录。把 `<absolute-market-intel-checkout>`
替换为它的绝对路径，并确认其中存在 `skills/market-intel/scripts/console.py` 和 `.claude-plugin/plugin.json`。
安装插件不会让这些脚本出现在当前项目目录中。

`market-intel` 是**带 config 的 skill**, 它从一个**独立、私有**的伴随 config 仓读取每用户状态(密钥、已装工具
注册表)。仓根契约见 [CONFIG.md](CONFIG.md);权威深规范见
[`companion-config-spec.md`](skills/market-intel/reference/companion-config-spec.md)(v1.3, STABLE)。

- **挂载：** 按 Guards 的统一发现规则依次查 `MARKET_INTEL_DATA_DIR`、`MARKET_INTEL_CONFIG`、已证明的同级伴生仓。完整顺序与目录布局见 [CONFIG.md](CONFIG.md#discovery-convention-e2)。
- **首次配置：** 空的 `tools: []` 会报 NOT READY。先填写启用工具的标识和两份模板，再跑 doctor；运行写入前还需建立伴生仓的 data/。
  ```bash
  python "<absolute-market-intel-checkout>/scripts/init_config.py"        # 生成符合规范的 config 骨架(确定性)
  export MARKET_INTEL_CONFIG=<伴生仓目录>  # 伴生仓就在本仓旁边时不需要
  python "<absolute-market-intel-checkout>/scripts/verify_config.py"       # doctor:逐项 PASS/FAIL,明确报缺什么
  ```
- **切换 config(即插即用):** 把环境变量指向另一个 config 目录即可， config 自包含，同时清除或更新 DATA 覆盖值：
  `export MARKET_INTEL_CONFIG=~/configs/work` ↔ `~/configs/personal`。
- **密钥：** 按伴生仓声明的存储模式维护。Mode A 仅在 PRIVATE Git 仓中记录凭据；
  Mode B 忽略凭据文件，并要求另行备份。参考部署用的是带金库投影的 Mode B：`secrets/<slug>.env`
  是从加密凭据金库生成、被 gitignore 的明文文件，新密钥先存进金库再重新生成。自带初始化工具只支持 Mode B。两种模式都禁止把密钥写进公开工具仓，
  详见 [CONFIG.md](CONFIG.md#secrets-and-storage-modes-e6)。

---

## 目录浏览与当前操作状态

维护控制台保留 `status`、`tool <slug>`、`connect <slug>`。浏览目录不要求初始化
DATA，不探测机器清单，也不写文件。`--capability` 为目录中的 `source_id` 指定操作，默认使用该条目的 `capability_id`。
当前证据通过 `MARKET_INTEL_HOST`、`MARKET_INTEL_SESSION_ID` 和
`MARKET_INTEL_CAPABILITIES` 提供。[schema v1 说明](skills/market-intel/reference/host-capabilities.md)
列出了 `available-now`、带原因的 `setup` 和有证据支持的 `hard-gap` 的判定条件。

只有显式 `--refresh` 才采集机器清单，并写入 PRIVATE 伴生仓的 Git 工作树
（运行时只检查路径，PRIVATE 由提交期钩子把关）。写入失败会返回非零状态，保留先前快照。离线回归测试不能证明真实调研、
已安装宿主或服务商当前可用。

## 快速开始， 装免费无密钥三件套（3 分钟）

以下三个免费、无需密钥的 MCP 分别提供 Hacker News 讨论、全球新闻与趋势、研究论文的访问路线：

```bash
# 1. Hacker News (社区)
claude mcp add -s user mcp-hn -- uvx mcp-hn

# 2. GDELT (全球新闻 + 趋势,无 key)
claude mcp add -s user gdelt -- uvx gdelt-mcp

# 3. arXiv (研究论文,无 key)
claude mcp add -s user arxiv -- uvx arxiv-mcp-server
```

然后**重启 Claude 会话**，核验这个会话中的选定操作。
使用 **Codex** 时，在 Codex 的 MCP 设置或已安装 app 中启用来源，重连后检查 Codex
当前可调用的工具。Claude 的配置不能证明 Codex 可用。详见[宿主证据说明](skills/market-intel/reference/host-capabilities.md)。

接着说： `调研一下 AI agent 工具生态的趋势`。skill 会用通过核验的来源检索社区信号、趋势和论文，再生成带引用的报告。只有选定来源通过当前操作和内容核验后，才把它计为可用。

[60 秒演示](#60-秒演示)说明付费 X 数据、Bright Data、Keepa 等专业来源如何参与调研。

### 按任务查阅文档

| 你想做的… | 打开这个 |
|---|---|
| **直接用 skill**(让它自动触发跑研究) | 宿主加载 skill 后，直接输入研究问题。 |
| **装第一个专用 MCP**(比如真 X 数据源 / 金融 API) | `skills/market-intel/reference/install-guide.md`, L0 装机机制；然后 `skills/market-intel/reference/tools/<slug>.md` 看你从下面源矩阵挑的那个工具。 |
| **建私有 companion config repo** 跨机持久化你的安装状态 + 密钥(>1 工具时推荐) | `skills/market-intel/reference/companion-config-repo.md`, 概述 + 教程。然后 `companion-config-spec.md`(正式契约)和 `companion-config-hardening.md`(首次推送**前**做 GitHub 端锁定)。 |

---

## 60 秒演示

你说：

```
调研一下 <产品> 的竞争格局和 X 舆情，再看看有没有套利空间
```

会发生：

1. **分诊** → 映射到 `x-twitter`、`trends-discovery`、`ecommerce-arbitrage`；选定深度档位并绑死上限（fan-out 不会失控）。
2. **检测** → 检查当前宿主会话开放的工具，核验选定的 X 或电商操作，并说明还缺哪些配置或证据。
3. **引导安装**（不阻塞）→ "这依赖真实 X 数据。装 twitterapi.io：`claude mcp add -s user ...`, 注意需重连会话才生效。本轮先用网页兜底并标注缺口。"
4. **委托** → fan-out 子任务 / 调 `deep-research`，每个返回**结构化证据单元**（`论断·来源·原文引用·等级·日期·置信度`），而非原始网页堆。
5. **护栏** → 独立 verifier 重新 fetch 每条引用 URL；决策级结论需 ≥2 个独立源；专门的反向检索子任务去挖风险/失败案例。
6. **报告** → 带数据快照日期、源等级标注、分歧矩阵、强制的**风险与反方证据**章节，以及显式的**"配了 X 源可更深"**缺口清单。

### 拿这些当你的第一个真实查询

装完上面的快速开始后，试试用一个具体课题触发 skill：

- `调研一下 AI agent 工具生态最近一个月的趋势`, 跑 趋势 + 社区 + 前沿研究
- `compare the top 3 hosted MCP marketplaces (Smithery / Glama / PulseMCP) — coverage, pricing, signal-to-noise`，跑 trends-discovery + web-scraping
- `find me 3 underrated open-source web-scraping tools released in 2026 with > 200 stars`, 跑 web-scraping + GitHub 星速发现
- `who's been launching credible LLM eval skills in the last 3 months`, 跑 ready-skills + 前沿研究

报告列明已用来源和缺少的专业访问能力。缺口中的配置步骤能补足所需覆盖时，再查安装指南。

---

## 速览 skill

### 源矩阵（15 个方向）

每个方向分片记录推荐来源、访问路线、检测与安装方法。先加载相关方向，再查所选的
[工具文档](skills/market-intel/reference/tools/index.md)，获取安装、鉴权、用法和排障步骤。

| 方向 | 首选（壁垒路线） |
|---|---|
| [x-twitter](skills/market-intel/reference/domains/x-twitter.md) | twscrape ③ · playwright ④ · twitterapi.io ② 转售 |
| [reddit-community](skills/market-intel/reference/domains/reddit-community.md) | HN MCP ① · reddit-mcp-buddy ① |
| [web-scraping](skills/market-intel/reference/domains/web-scraping.md) | Tavily/Exa + Firecrawl + Bright Data |
| [ecommerce-arbitrage](skills/market-intel/reference/domains/ecommerce-arbitrage.md) | Keepa ① 官方（卖家侧） |
| [finance-markets](skills/market-intel/reference/domains/finance-markets.md) | SEC EDGAR + FRED ① 免费 |
| [crypto-defi](skills/market-intel/reference/domains/crypto-defi.md) | CoinGecko ① + ccxt |
| [seo-keywords](skills/market-intel/reference/domains/seo-keywords.md) | GSC ① 免费 + DataForSEO ② |
| [social-publishing](skills/market-intel/reference/domains/social-publishing.md) | Buffer ① · Postiz 开源 |
| [content-cms](skills/market-intel/reference/domains/content-cms.md) | Sanity/WordPress MCP ① |
| [leadgen-crm](skills/market-intel/reference/domains/leadgen-crm.md) | Apollo.io ① + Hunter ① |
| [trends-discovery](skills/market-intel/reference/domains/trends-discovery.md) | GDELT + Product Hunt MCP ① 免费 |
| [frontier-research](skills/market-intel/reference/domains/frontier-research.md) | arXiv API + HF Daily Papers ① 免费 |
| [ready-skills](skills/market-intel/reference/domains/ready-skills.md) | coreyhaines31/marketingskills |
| [browser-automation](skills/market-intel/reference/domains/browser-automation.md) | playwright MCP + browser-use / crawl4ai ④ |
| [consumer-price-compare](skills/market-intel/reference/domains/consumer-price-compare.md) | **委托给姊妹 skill** shopping-aggregator |

twikit 仅在重新核验操作后作为有条件的备选；时效限制见
[X 方向说明](skills/market-intel/reference/domains/x-twitter.md)。

**壁垒路线：** ① 官方 API（合规、多为付费）· ② 转售 API（服务商承担壁垒、便宜、灰区）· ③ 自托管抓取（逆向 API、免费、自备账号+代理、有封号风险）· ④ **浏览器自动化 / 模拟人**,真实登录态浏览器（playwright MCP + 免费开源仓库）。浏览器可以读取 API 未提供的渲染后或登录后字段，无需 API 费用。skill 在适用时**优先走路线 ④**，只在需要它无法回溯的历史数据（如 Keepa 历史价）、规模化可靠性、或合规（无封号风险）时才用 ①/②。

三层安装指南：[`install-guide.md`](skills/market-intel/reference/install-guide.md)（L0 安装机制）→ [`pricing-install.md`](skills/market-intel/reference/pricing-install.md)（L1 逐方向命令 + 价格，带 `last_verified` 时间戳）→ [`tools/<slug>.md`](skills/market-intel/reference/tools/index.md)（L2 逐工具）。时效价格引用前请到官网二次核实。

### 姊妹 skill, 消费侧特化

对于**消费者购物比价**（Amazon / eBay / Walmart / Target / 淘宝 / 京东 价格对比 + Keepa /
Camelcamelcamel / 慢慢买 历史价 + Capital One Shopping / Karma / 购物党 优惠码 + Honey 2026
信任事件），market-intel 委托给姊妹 skill：
**[`shopping-aggregator`](https://github.com/DaizeDong/shopping-aggregator)**。market-intel
管广义商业调研+卖家侧 ecommerce-arbitrage；shopping-aggregator 管消费者购买决策。两个 skill 可
共存，见 [`consumer-price-compare`
shard](skills/market-intel/reference/domains/consumer-price-compare.md) 路由逻辑。

```
/plugin install github:DaizeDong/shopping-aggregator
```

---

## 如何触发

遇到 `市场调研`、`competitor analysis`、`research this market`、`find arbitrage opportunities`、
`X/Twitter sentiment`、`SEO intel`、`product trends`、`调研这个市场`、`竞品分析`、`找套利机会`、
`X/推特舆情`、`SEO 情报`、`产品趋势` 等会自动触发。要刷新源矩阵，说 `刷新工具库` /
`refresh the market-intel source matrix`。

单点查询或纯网页报告它会主动让位（用普通搜索 / `deep-research`）；学术文献交给 `research-lit`。

---

## 示例输出

[报告模板](skills/market-intel/reference/report-template.md)包含快照日期、分方向发现、置信度、
分歧矩阵、**风险与反方证据**、来源清单，以及**配了 X 源可更深**的缺口说明。
子任务返回结构化证据单元（`论断·来源·原文引用·等级·日期·置信度`），供主任务综合。
结论进入报告前，须满足下面的检查要求。

---

## 质量护栏

合成阶段强制执行的硬规则（见 [SKILL.md](skills/market-intel/SKILL.md)）：

- **引用回验闸门**, 独立 verifier 重新 fetch 每条引用 URL，确认页面确含该数值（逐字引文）。死链丢弃；无引文的数字降级为"未证实"。
- **决策级结论需 ≥2 个独立源**；每条标置信度高/中/低。
- **源等级** L1 一手 → L5 兜底/推断；厂商自述不得作为唯一支撑。
- **拒绝静默降级**, 从壁垒源回落到网页，必须在对应章节标注。
- **时效数据打双日期**, 每个价格/政策带抓取日 + 发布日。
- **强制反方检索**, 反向检索子任务挖骗局/失败/风险；套利类强制列执行摩擦。
- **亮出冲突而非抹平**；**失败转为显式覆盖缺口**。

---

## 局限

- 覆盖范围取决于已连接来源及其通过核验的操作。缺少专业访问能力时，网页备选需要明确标注。
- 目录条目、价格和政策会过时。每月刷新和每周动态采集已于 2026-10-01 退役，现在按
  [刷新协议](skills/market-intel/reference/refresh-protocol.md)手动启动。
  [ROADMAP.md](ROADMAP.md#maintenance-cadence) 中的复核频率是安排工作的参考。
- 确定性检查覆盖已声明的不变量；真实调研、来源可用性和恢复成功需要相应操作的证据。

---

## 致谢与引用

本仓库用 [skill-smith](https://github.com/DaizeDong/skill-smith) v0.2.0 构建。脚手架和规范检查来自 skill-smith（MIT）；market-intel 使用自己的 [LICENSE](LICENSE)。引用 market-intel 请用 [CITATION.cff](CITATION.cff)（GitHub 上的 "Cite this repository"）。

## 语言

English（[`README.md`](README.md)，权威版本）· 中文（`README_CN.md`）。

---

## Roadmap · 贡献 · 许可

见 [ROADMAP.md](ROADMAP.md) · [CONTRIBUTING.md](CONTRIBUTING.md) · [LICENSE](LICENSE)（MIT）。

想加一个工具、修一个挂掉的条目、或者提一个新方向?[CONTRIBUTING.md](CONTRIBUTING.md) 是一页指南，
覆盖 3 种贡献模式、4 文件同步规则、PR 必过的验证闸门。更深的设计文档：[PHILOSOPHY.md](PHILOSOPHY.md) ·
[CONSTITUTION.md](CONSTITUTION.md) · [EVOLUTION.md](EVOLUTION.md)。
