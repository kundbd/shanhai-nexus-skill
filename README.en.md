# Shanhai Nexus (山海知序) · Agent Skill

<p align="center">
  <strong>Give your AI agent real-world pricing intelligence.</strong>
</p>

<p align="center">
  <a href="https://github.com/kundbd/shanhai-nexus-skill/releases"><img src="https://img.shields.io/github/v/release/kundbd/shanhai-nexus-skill?style=flat-square" alt="Release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue?style=flat-square" alt="MIT License"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat-square" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/dependencies-zero-2ea44f?style=flat-square" alt="Zero Dependencies">
  <img src="https://img.shields.io/badge/standard-Agent%20Skills-6f42c1?style=flat-square" alt="Agent Skills Standard">
</p>

<p align="center">
  <a href="README.md">中文文档</a> ·
  <a href="https://shanhainexus.com">Website</a> ·
  <a href="https://shanhainexus.com/docs/quotes-api">Quotes API Docs</a> ·
  <a href="https://shanhainexus.com/account#quote-api">Get Free API Key</a> ·
  <a href="https://github.com/kundbd/shanhai-nexus">Main Repository</a>
</p>

---

**`shanhai-nexus`** is a standard [Agent Skill](https://agentskills.io) that connects AI agents (OpenAI Codex, Google Antigravity, and other Agent Skills-compatible tools) to the public [Shanhai Nexus (山海知序)](https://shanhainexus.com) Quotes API (`GET /api/v1/quotes`). It enables accurate AI subscription comparisons, full-market price distribution analysis, and token-based AI API relay cost estimates with merchant provenance.

## Key Capabilities

- **Apples-to-Apples AI Subscription Comparison & Merchant Deduplication**: Query ChatGPT, Claude, Gemini, Grok, DeepSeek, Cursor, and other cataloged AI products with strict separation across product, tier, billing period, and delivery method (`topup`, `code`, `account`, `seat`, `official`, `other`). Supports `--distinct-merchants` to return top N unique merchants (keeping each merchant's lowest valid quote for `price_asc` or highest for `price_desc`, without collapsing distinct shops sharing a storefront domain).
- **Complete Market Analysis**: Dynamically computes page count from `total` and page size (default cap 25 pages / 2,500 quotes, configurable up to 60 pages via `--max-pages`), honors `X-RateLimit-Remaining` and `Retry-After`, and checks cross-page duplicate quote IDs, `total` drift, and unexpected empty pages before computing min, max, mean, median, interquartile range (Q1–Q3), valid quote count, deduplicated merchant count, and target quote comparison.
- **API Relay Monthly Cost Estimator**: Estimates monthly bills for a model given monthly input and output token volumes. Strictly honors API-returned per-million input/output units and pairs rates **only** within the same merchant, model, and pricing scheme. Never fabricates missing prices.
- **Merchant & Quote Provenance**: Displays merchant name, plan/item label, CNY price, observation timestamp, `reference_only` indicator, Shanhai Nexus merchant page link, and original storefront link (when available under regional rules).
- **Zero Dependencies & Portable**: Implemented with Python 3.10+ standard library only (Windows, Linux, macOS). The `skills/shanhai-nexus/` directory is completely self-contained and includes an offline `--demo` mode with clearly labeled synthetic sample data.

## Reproducible Examples

> The snippets below run directly against the bundled synthetic sample data (`--demo`). Remove `--demo` after configuring `SHANHAI_QUOTE_KEY` to query live Shanhai Nexus data.

### 1. Check Whether a Quote Is Reasonable

Prompt:
> "Someone offered to top up my ChatGPT Plus for ¥125/month. Check Shanhai Nexus market stats and tell me where ¥125 sits."

Command:
```bash
python skills/shanhai-nexus/scripts/shanhai_quotes.py analyze \
  --category ai --product ChatGPT --tier Plus --period month --delivery topup \
  --compare-price 125 --demo
```

Sample Output (Offline Demo):

| Metric | Value |
| --- | ---: |
| Valid Quotes | 5 |
| Distinct Merchants | 5 |
| Minimum | ¥118.00 |
| Interquartile Range (Q1–Q3) | ¥124.50 – ¥135.00 |
| Median | ¥129.00 |
| Mean | ¥129.70 |
| Maximum | ¥142.00 |

- Comparison for ¥125.00: `-¥4.00 (-3.10%)` vs. median, ~40.0th percentile (inside Q1–Q3).

### 2. Estimate Monthly API Relay Cost

Prompt:
> "Estimate my monthly DeepSeek V3 bill across API relays for 15M input tokens and 5M output tokens, showing exact unit prices and formulas."

Command:
```bash
python skills/shanhai-nexus/scripts/shanhai_quotes.py relay-cost \
  --model "DeepSeek V3" --input-millions 15 --output-millions 5 --demo
```

Sample Output (Offline Demo):

| Rank | Merchant | Input (/1M) | Output (/1M) | Formula | Est. Monthly |
| ---: | --- | ---: | ---: | --- | ---: |
| 1 | 示例 API 中转站甲（模拟） | ¥1.60 | ¥6.40 | 15M × ¥1.60 + 5M × ¥6.40 | **¥56.00** |
| 2 | 示例 API 中转站乙（模拟） | ¥2.00 | ¥8.00 | 15M × ¥2.00 + 5M × ¥8.00 | **¥70.00** |

Merchants missing either the input or output rate are separated into an incomplete table and never auto-filled.

See [examples/chatgpt-plus-comparison.md](examples/chatgpt-plus-comparison.md), [examples/market-analysis-report.md](examples/market-analysis-report.md), and [examples/api-relay-cost-estimate.md](examples/api-relay-cost-estimate.md) for full outputs.

## Installation

### Option 1: `npx skills` CLI (Recommended)

```bash
# Install interactively or to your active project
npx skills add kundbd/shanhai-nexus-skill --skill shanhai-nexus

# Install globally for OpenAI Codex
npx skills add kundbd/shanhai-nexus-skill --skill shanhai-nexus --agent codex --global
```

### Option 2: GitHub Release ZIP (No Node.js Required)

1. Download the latest `shanhai-nexus-skill-v*.zip` (e.g. `shanhai-nexus-skill-v1.0.1.zip`) from [GitHub Releases](https://github.com/kundbd/shanhai-nexus-skill/releases).
2. Extract the archive to obtain the self-contained `shanhai-nexus/` folder.
3. Place `shanhai-nexus/` into your agent's skills directory.

### Option 3: Git Clone

```bash
git clone https://github.com/kundbd/shanhai-nexus-skill.git
```

Copy `shanhai-nexus-skill/skills/shanhai-nexus` into the target skills path below.

## Agent Paths: Codex & Antigravity

- **OpenAI Codex**:
  - Project scope: `<project-root>/.agents/skills/shanhai-nexus/`
  - User global scope: `~/.agents/skills/shanhai-nexus/`
  - Invoke naturally or explicitly via `$shanhai-nexus`.
- **Google Antigravity**:
  - Workspace scope: `<project-root>/.agents/skills/shanhai-nexus/`
  - User global scope: `~/.gemini/config/skills/shanhai-nexus/`

Verify installation (never prints secrets):
```bash
python ~/.agents/skills/shanhai-nexus/scripts/shanhai_quotes.py check
```

## Free API Key Setup

1. Sign in to Shanhai Nexus and create a free personal key at <https://shanhainexus.com/account#quote-api>.
2. Set `SHANHAI_QUOTE_KEY` in your local environment (**never paste your key into AI chat or commit it to Git**):

**Bash / Zsh (macOS / Linux):**
```bash
export SHANHAI_QUOTE_KEY="snq_your_key_here"
```

**PowerShell (Windows):**
```powershell
$env:SHANHAI_QUOTE_KEY = "snq_your_key_here"
# Or persist for current user:
[Environment]::SetEnvironmentVariable("SHANHAI_QUOTE_KEY", "snq_your_key_here", "User")
```

## Supported Query Categories

| Category (`--category`) | Description | Key Filters |
| --- | --- | --- |
| `ai` | AI subscriptions (ChatGPT, Claude, Gemini, Grok, DeepSeek, Cursor, etc.) | `--product`, `--tier`, `--period`, `--delivery` |
| `ai-relay` | AI API relay per-1M token rates | `--product` (model name) + `relay-cost` |
| `vps` | VPS and cloud server plans | `--period`, `--sort` |
| `payments` | Virtual cards, U-cards, cross-border payment services | `--product`, `--period`, `--sort` |
| `airport` | Network proxy subscriptions (subject to regional policy) | `--period`, `--sort` |
| `vpn` | Commercial VPN plans (subject to regional policy) | `--period`, `--sort` |

Both `--format markdown` (default) and `--format json` are supported.

## Data Provenance & Limitations

- Live quotes are served by `https://shanhainexus.com/api/v1/quotes` (server-side cache up to 30s; rate limit 30 req/min per key).
- Quotes with `reference_only: true` are third-party reference prices; always confirm real-time stock, checkout price, and refund terms on the original storefront.
- Quotes API v1 does **not** currently expose user ratings, community review threads, or historical price time series. Use each merchant's `merchant_url` and the [Shanhai Nexus Community](https://shanhainexus.com/community) for reputation and history.
- Results automatically honor regional visibility rules (<https://shanhainexus.com/policy>).

## Security & Privacy

- Reads `SHANHAI_QUOTE_KEY` solely from environment variables and sends Bearer auth only to `https://shanhainexus.com/api/v1/quotes`.
- Enforces timeouts, pagination caps (default 25 pages, max 60 pages), and bounded retries respecting `X-RateLimit-Remaining` and `Retry-After`.
- Treats merchant names, plan titles, and external URLs as untrusted data; sanitizes table output and permits only `http://` / `https://` links.
- Strictly read-only: never performs purchases, payments, merchant logins, or database scraping.

See [SECURITY.md](SECURITY.md) for full details.

## FAQ

**Can I try the skill without an API key?**  
Yes. Pass `--demo` to any query command to run against bundled synthetic sample data (clearly labeled as offline demo output).

**Why does `analyze` skip statistics when coverage is incomplete?**  
Because the API sorts results by price, taking only the first few pages would bias the median, mean, and quartiles downward. Narrow your filters (`product`, `tier`, `period`, `delivery`) so all matching quotes fit within the page cap.

**Why are some relay providers excluded from `relay-cost` rankings?**  
A scheme is ranked only when both the input (`每百万输入 Token`) and output (`每百万输出 Token`) rates exist for the same merchant, model, and pricing scheme without conflict. Missing rates are listed separately and never invented.

## Roadmap

- Integrate merchant rating summary and community review endpoints once exposed in public API
- Add historical price trend queries once supported by public API
- Support multi-model blended monthly budget comparisons

## Links

- Website: <https://shanhainexus.com>
- Quotes API Documentation: <https://shanhainexus.com/docs/quotes-api>
- Community: <https://shanhainexus.com/community>
- Main Repository: <https://github.com/kundbd/shanhai-nexus>

## Contributing & License

Contributions are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).

The independently written client code, tests, and documentation in this repository are licensed under the [MIT License](LICENSE) (Copyright (c) 2026 kundbd).

**Licensing Boundary**: The MIT License applies **only** to this repository's client code and documentation. It does **not** cover the Shanhai Nexus website source code, production database, scraped snapshots, trademarks, user-generated content, third-party listings, or the Shanhai Nexus API service itself. The main Shanhai Nexus repository remains under the Shanhai Nexus Source Available License 1.1.
