# 山海知序 Shanhai Nexus · Agent Skill

<p align="center">
  <strong>让你的 AI 在花钱之前，先查一查市场行情。</strong>
</p>

<p align="center">
  <a href="https://github.com/kundbd/shanhai-nexus-skill/releases"><img src="https://img.shields.io/github/v/release/kundbd/shanhai-nexus-skill?style=flat-square" alt="Release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue?style=flat-square" alt="MIT License"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat-square" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/dependencies-zero-2ea44f?style=flat-square" alt="Zero Dependencies">
  <img src="https://img.shields.io/badge/standard-Agent%20Skills-6f42c1?style=flat-square" alt="Agent Skills Standard">
</p>

<p align="center">
  <a href="README.en.md">English</a> ·
  <a href="https://shanhainexus.com">山海知序官网</a> ·
  <a href="https://shanhainexus.com/docs/quotes-api">报价 API 文档</a> ·
  <a href="https://shanhainexus.com/account#quote-api">免费申请 Key</a> ·
  <a href="https://github.com/kundbd/shanhai-nexus">主项目仓库</a>
</p>

---

**`shanhai-nexus`** 是面向 AI Agent 的标准 [Agent Skills](https://agentskills.io) 技能包，封装了[山海知序（Shanhai Nexus）](https://shanhainexus.com)公开报价 API（`GET /api/v1/quotes`）。安装后，你的 AI 助手（Codex、Antigravity 及其他兼容 Agent Skills 标准的智能体）可以直接查询公开报价、做同口径市场行情分析、按 Token 用量估算 API 中转月费，并给出可溯源的商家与原商品链接。

## 核心特性

- **AI 订阅同口径比价与商家去重**：支持 ChatGPT、Claude、Gemini、Grok、DeepSeek、Cursor 等站内已收录产品，按产品、订阅等级、周期与交付方式（代充 / 卡密 / 成品号 / 共享席位 / 官方订阅）严格分桶；支持 `--distinct-merchants` 按独立商家去重（保留价格升序最低有效报价或降序最高有效报价，且绝不因共享平台主域名而合并不同店铺）。
- **严谨的市场行情分析**：根据 `total` 与分页大小动态计算页数（默认支持最高 25 页 / 2,500 条，可通过 `--max-pages` 调至最高 60 页），结合 `X-RateLimit-Remaining` 与 `Retry-After` 管理限频，并校验跨页重复 ID、`total` 变化与意外空页；仅在完整覆盖时输出最低价、最高价、平均价、中位数、四分位区间（Q1–Q3）、有效报价数、去重商家数及指定报价对比。
- **API 中转月费估算**：按模型名称和每月输入/输出 Token 用量，严格区分「每百万输入 Token」与「每百万输出 Token」，仅对**同一商家、同一模型、同一计价方案**进行配对计算；缺失输入或输出单价时明确提示，绝不自行补全。
- **商家与报价溯源**：展示商家名称、商品/套餐、人民币报价、观测时间、`reference_only` 第三方参考价标注、山海知序商家页链接与原始商品链接。
- **零第三方依赖，跨平台**：纯 Python 3.10+ 标准库实现，兼容 Windows、Linux 和 macOS；独立 Skill 目录可直接复制安装；支持 `--demo` 离线模拟体验。

## 功能展示与可复现示例

> 以下输出由仓库内置脱敏模拟样本（`--demo`）直接运行生成，方便在未配置 API Key 时立即复现；配置 `SHANHAI_QUOTE_KEY` 并去掉 `--demo` 即可查询山海知序实时公开数据。

### 示例 1：判断某个报价在市场中处于什么水平

自然语言提问：
> 「有人报价 125 元一个月帮我代充 ChatGPT Plus，帮我查一下山海知序的行情，看看这个价格处于什么区间？」

对应命令：
```bash
python skills/shanhai-nexus/scripts/shanhai_quotes.py analyze \
  --category ai --product ChatGPT --tier Plus --period month --delivery topup \
  --compare-price 125 --demo
```

输出摘录（离线演示样本）：

| 指标 | 数值 |
| --- | ---: |
| 有效报价数 | 5 |
| 去重商家数 | 5 |
| 最低价 | ¥118.00 |
| 四分位区间 (Q1–Q3) | ¥124.50 – ¥135.00 |
| 中位数 | ¥129.00 |
| 平均价 | ¥129.70 |
| 最高价 | ¥142.00 |

- 指定报价对比（¥125.00）：较中位数 -¥4.00（-3.10%），处于约 **40.0%** 分位，常见四分位区间（Q1–Q3 内）。

### 示例 2：按月 Token 用量估算 API 中转月费

自然语言提问：
> 「我每个月大概用 1500 万输入 Token、500 万输出 Token 跑 DeepSeek V3，帮我用山海知序数据算下哪家 API 中转站最便宜，列出计算过程。」

对应命令：
```bash
python skills/shanhai-nexus/scripts/shanhai_quotes.py relay-cost \
  --model "DeepSeek V3" --input-millions 15 --output-millions 5 --demo
```

输出摘录（离线演示样本）：

| 排名 | 商家 | 输入单价(/1M) | 输出单价(/1M) | 计算过程 | 预计月费 |
| ---: | --- | ---: | ---: | --- | ---: |
| 1 | 示例 API 中转站甲（模拟） | ¥1.60 | ¥6.40 | 15M × ¥1.60 + 5M × ¥6.40 | **¥56.00** |
| 2 | 示例 API 中转站乙（模拟） | ¥2.00 | ¥8.00 | 15M × ¥2.00 + 5M × ¥8.00 | **¥70.00** |

> 仅有输入单价、缺失输出单价的商家会单独列在「缺失报价方案」中，不参与月费排序，也不自行补齐价格。

更多示例见 [examples/chatgpt-plus-comparison.md](examples/chatgpt-plus-comparison.md)、[examples/market-analysis-report.md](examples/market-analysis-report.md) 与 [examples/api-relay-cost-estimate.md](examples/api-relay-cost-estimate.md)。

## 快速安装

本仓库遵循开放的 [Agent Skills](https://agentskills.io) 目录结构，实际技能位于 `skills/shanhai-nexus/`，不依赖仓库外部文件。

### 方式一：使用 `npx skills` CLI 安装（推荐）

如果你的环境已安装 Node.js，可使用 [Vercel Labs Skills CLI](https://github.com/vercel-labs/skills) 一键安装：

```bash
# 安装到当前项目或交互式选择目标 Agent
npx skills add kundbd/shanhai-nexus-skill --skill shanhai-nexus

# 仅针对 Codex 全局安装
npx skills add kundbd/shanhai-nexus-skill --skill shanhai-nexus --agent codex --global
```

### 方式二：下载 GitHub Release 标准 ZIP 安装（无需 Node.js）

1. 前往 [Releases 页面](https://github.com/kundbd/shanhai-nexus-skill/releases) 下载最新版本的 `shanhai-nexus-skill-v*.zip`（例如 `shanhai-nexus-skill-v1.0.1.zip`）。
2. 解压后得到 `shanhai-nexus/` 目录（内含 `SKILL.md`、`scripts/`、`references/`、`assets/`）。
3. 将整个 `shanhai-nexus/` 文件夹放入对应智能体的 Skills 目录。

### 方式三：Git 克隆手动复制

```bash
git clone https://github.com/kundbd/shanhai-nexus-skill.git
```

然后按下方路径复制 `shanhai-nexus-skill/skills/shanhai-nexus` 目录即可。

## Codex 与 Antigravity 安装路径

### OpenAI Codex

Codex 自动扫描项目级与用户级 `.agents/skills/` 目录：

- **项目级**（团队共享）：`<你的项目根目录>/.agents/skills/shanhai-nexus/`
- **用户全局**：`~/.agents/skills/shanhai-nexus/`

在 Codex 中可直接用自然语言触发，或输入 `$shanhai-nexus` 显式调用。

### Google Antigravity

Antigravity 支持工作区与全局两级 Skill 发现：

- **工作区级**：`<你的项目根目录>/.agents/skills/shanhai-nexus/`
- **本机全局**：`~/.gemini/config/skills/shanhai-nexus/`（Windows 为 `%USERPROFILE%\.gemini\config\skills\shanhai-nexus\`）

安装完成后，确保目标路径下存在 `shanhai-nexus/SKILL.md`。可运行环境检查确认脚本可用：

```bash
python ~/.agents/skills/shanhai-nexus/scripts/shanhai_quotes.py check
```

## 申请免费 API Key 与环境变量配置

1. 登录山海知序并访问个人中心：[https://shanhainexus.com/account#quote-api](https://shanhainexus.com/account#quote-api)
2. 免费创建一个报价 API Key（格式为 `snq_...`，完整 Key 仅在创建时显示一次，请妥善保存）。
3. 在本机环境变量中设置 `SHANHAI_QUOTE_KEY`（**请勿将真实 Key 发送给 AI 对话窗口，也不要写入代码或 Git 仓库**）：

**Windows PowerShell（当前会话）：**
```powershell
$env:SHANHAI_QUOTE_KEY = "snq_your_key_here"
```

**Windows PowerShell（持久化到当前用户）：**
```powershell
[Environment]::SetEnvironmentVariable("SHANHAI_QUOTE_KEY", "snq_your_key_here", "User")
```

**macOS / Linux（Bash / Zsh）：**
```bash
export SHANHAI_QUOTE_KEY="snq_your_key_here"
```

**验证配置（不会打印 Key 明文）：**
```bash
python skills/shanhai-nexus/scripts/shanhai_quotes.py check
```

## 支持的查询类型

| 分类 (`--category`) | 说明 | 常用筛选条件 |
| --- | --- | --- |
| `ai` | AI 订阅报价（ChatGPT、Claude、Gemini、Grok、DeepSeek、Cursor 等） | `--product`、`--tier`、`--period` (`month`/`year`)、`--delivery` (`topup`/`account`/`code`/`seat`/`official`/`other`) |
| `ai-relay` | AI API 中转按量单价（每百万输入/输出 Token） | `--product`（模型名，如 `DeepSeek V3`），配合 `relay-cost` 计算月费 |
| `vps` | VPS 与云主机公开报价 | `--period`、`--sort` |
| `payments` | U 卡、虚拟卡与跨境支付公开报价 | `--product`、`--period`、`--sort` |
| `airport` | 节点订阅服务报价（受地区展示规则约束） | `--period`、`--sort` |
| `vpn` | 商用 VPN 公开报价（受地区展示规则约束） | `--period`、`--sort` |

支持两种输出格式：`--format markdown`（默认，适合直接展示与阅读）与 `--format json`（适合程序与 Agent 二次处理）。

## 数据来源与局限性

- 所有在线报价均来自山海知序公开报价 API（`https://shanhainexus.com/api/v1/quotes`），服务端报价快照最多缓存 30 秒。
- 每条报价附带 `observed_at` 观测时间与 `reference_only` 字段；标注为 `reference_only: true` 的第三方参考价，其库存、实际结算价与售后条款请务必以原商品页为准。
- 公开报价 API v1 目前**暂不返回**商家评分、用户评论列表或历史价格曲线；需要核查口碑与历史价格时，请直接点击输出中的 `merchant_url` 商家详情页及[山海知序评论社区](https://shanhainexus.com/community)。
- 返回结果遵循请求来源地区的内容展示规则（详见[内容政策](https://shanhainexus.com/policy)），不同地区可见分类与外部链接可能存在差异。

## 隐私与安全

- **仅从环境变量读取密钥**：脚本只读取本地 `SHANHAI_QUOTE_KEY`，不接受命令行明文传入 Key，不会将 Key 写入日志或任何文件，也不会向非 `https://shanhainexus.com/api/v1/quotes` 地址发送凭据。
- **限频与温和重试**：遵守每分钟 30 次的限频策略，识别 `X-RateLimit-Remaining` 与 `Retry-After`，内置超时、分页上限（默认 25 页，最高 60 页）与有限重试，不支持批量镜像或抓取数据库。
- **防提示词注入**：将商家名称、商品标题和外部链接视为不可信外部数据；输出时对控制字符、表格分隔符与非 HTTP(S) 链接进行清洗。
- **只读消费参考**：绝不自动下单、代付、登录第三方商家站点或接触支付凭据。

更多细节请参阅 [SECURITY.md](SECURITY.md)。

## 常见问题

**Q：没有申请 API Key 可以先试用吗？**  
可以。所有查询命令都支持附加 `--demo` 参数，使用随 Skill 附带的脱敏模拟数据运行，结果会明确标注为离线演示数据。

**Q：为什么 `analyze` 命令提示「覆盖不完整」并跳过统计？**  
报价 API 按价格排序分页返回。如果匹配结果超过最大抓取页数，只拿前几页（最低价段）计算中位数或均价会严重失真。请补充更精确的 `product`、`tier`、`period`、`delivery` 参数，使结果控制在可完整拉取的范围内。

**Q：为什么 `relay-cost` 里有些中转站没有进入月费排名？**  
月费估算要求同一商家、同一模型、同一计价方案同时具备有效的「每百万输入 Token」和「每百万输出 Token」报价。如果某商家缺失其中一项，或同方案存在冲突价格，客户端会将其单独列出而不会自行估算补全。

**Q：能否用本 Skill 自动帮我购买或充值？**  
不能。山海知序与本 Skill 仅提供公开报价与溯源信息，不介入交易与支付流程。

## 后续路线图

- 待山海知序公开 API 扩展后，接入商家评分摘要与评价查询接口
- 待公开 API 支持后，接入商品历史价格趋势与波动分析
- 增强多模型 API 组合用量对比（如主模型 + 轻量辅助模型混合账单）
- 提供更多跨 Agent 环境的安装与自动化验证脚本

## 相关链接

- 山海知序官网：[https://shanhainexus.com](https://shanhainexus.com)
- 报价 API 文档：[https://shanhainexus.com/docs/quotes-api](https://shanhainexus.com/docs/quotes-api)
- 评论社区：[https://shanhainexus.com/community](https://shanhainexus.com/community)
- 山海知序主项目仓库：[https://github.com/kundbd/shanhai-nexus](https://github.com/kundbd/shanhai-nexus)

## 贡献指南与许可证

欢迎通过 Issue 或 Pull Request 提出改进建议，详情见 [CONTRIBUTING.md](CONTRIBUTING.md)。

本仓库独立编写的 Agent Skill 客户端代码、测试与文档采用 [MIT License](LICENSE) 开源（Copyright (c) 2026 kundbd）。

**开源边界说明**：MIT 许可证仅适用于本仓库独立编写的客户端与文档，**不覆盖**山海知序主站源码、正式站数据库、采集快照、商标、用户生成内容、第三方商品信息及山海知序 API 服务本身。山海知序主仓库继续适用其原有的《山海知序源码可见许可 1.1》。
