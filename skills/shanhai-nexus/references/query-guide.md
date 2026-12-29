# Natural Language Query & Parameter Guide

Use this reference to map user requests accurately to `shanhai_quotes.py` arguments without mixing incompatible buckets.

## 1. AI Subscription Products (`--category ai`)

Common catalog product values:
- `ChatGPT` (also covers Codex subscription offers; note `Codex 接码` is a separate per-use SMS verification product)
- `Claude`
- `Gemini` (also covers Google AI Plus / Pro / Ultra)
- `Grok` (also covers SuperGrok)
- `DeepSeek`
- `Perplexity`
- `Cursor`
- `Windsurf`
- `Copilot`
- `Suno`
- `Midjourney`
- `Notion AI`
- `Kimi`
- `Qwen`
- `Doubao`

## 2. Subscription Tiers (`--tier`)

- **ChatGPT**: `Go`, `Plus`, `Pro 100`, `Pro 200`, `Pro 500`, `Business`, `Enterprise`, `Edu`
  - Note: OpenAI's `$200` Pro tier is normalized as `Pro 200` (not bare `Pro`).
- **Claude**: `Pro`, `Max`, `Ultra`, `Team`, `Enterprise`
  - Note: Claude Max 5x maps to `Max`; Claude Max 20x maps to `Ultra`.
- **Other AI products**: `Pro`, `Pro+`, `Max`, `Ultra`, `Premium`, `Premium+`, `Super`, `SuperGrok`, `SuperGrok Heavy`, `Team`, `Business`, `Enterprise`, `Edu`.

## 3. Delivery Methods (`--delivery`)

Never compare different delivery methods in the same price ranking or market average:

| API Value | Chinese Term | Meaning |
| --- | --- | --- |
| `topup` | 代充 | Recharging or renewing the user's own existing account |
| `code` | 卡密 | Redeemable voucher, activation code, or gift card |
| `account` | 成品号 | Pre-made standalone account delivered with credentials |
| `seat` | 共享席位 | Shared account, team seat, or carpool slot |
| `official` | 官方订阅 | Official vendor list price |
| `other` | 其他报价 | Other delivery formats not classified above |

## 4. Billing Periods (`--period`)

- `month` (normalized by API to `月`): monthly billing / 30 days.
- `year` (normalized by API to `年`): annual billing / 12 months / 365 days.
- `每次`: per-use items such as `Codex 接码`.

## 5. API Relay Pricing (`--category ai-relay` & `relay-cost`)

- Relay quotes are keyed by model name in `product` (case-insensitive exact match on the API, e.g., `DeepSeek V3`, `Claude Sonnet 4`, `GPT-4o`, `Gemini 2.5 Pro`).
- Token billing units in `period`:
  - `每百万输入 Token` — CNY per 1,000,000 input tokens
  - `每百万输出 Token` — CNY per 1,000,000 output tokens
- When estimating monthly bills:
  1. Convert user volume to millions of tokens (e.g., 1,500 万 = `15`, 500 万 = `5`).
  2. Run `relay-cost --model "<Model>" --input-millions 15 --output-millions 5`.
  3. Only merchants with matching input AND output rates for the same model and pricing scheme appear in the ranked cost table. Missing rates are never guessed.

## 6. Other Supported Categories

- `--category vps`: Cloud servers and VPS plans.
- `--category payments`: Virtual cards, U-cards, and cross-border subscription payment services.
- `--category airport` / `--category vpn`: Network services (subject to request-region visibility rules).
