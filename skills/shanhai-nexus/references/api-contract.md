# Shanhai Nexus Quotes API v1 Contract

Official documentation: <https://shanhainexus.com/docs/quotes-api>

## Endpoint & Authentication

- **Endpoint**: `GET https://shanhainexus.com/api/v1/quotes`
- **Authentication**: `Authorization: Bearer $SHANHAI_QUOTE_KEY`
- **Key Issuance**: Free personal key issued at <https://shanhainexus.com/account#quote-api> (format `snq_<43 base64url chars>`). Full key is displayed only once upon creation.
- **Regional Visibility**: Results strictly follow the request origin region's visibility policy (`https://shanhainexus.com/policy`). Certain categories, merchants, or external `source_url` links may be omitted or `null` depending on region.

## Query Parameters

All query parameters are optional. Unknown parameters, duplicate keys, empty values, or values exceeding 100 characters return HTTP `400`.

| Parameter | Allowed Values / Format | Notes |
| --- | --- | --- |
| `category` | `ai`, `ai-relay`, `vps`, `payments`, `airport`, `vpn` | Exact match |
| `product` | Product or model name (e.g. `ChatGPT`, `Claude`, `DeepSeek V3`) | Case-insensitive exact match against `data[].product` |
| `tier` | Subscription tier (e.g. `Plus`, `Pro`, `Pro 200`, `Max`, `Ultra`) | Case-insensitive exact match against `data[].tier` |
| `period` | `month`, `year`, or exact catalog unit (e.g. `每百万输入 Token`, `每百万输出 Token`) | `month`/`月`/`月付` normalize to `月`; `year`/`年`/`年付` normalize to `年` |
| `delivery` | `topup`, `account`, `code`, `seat`, `official`, `other` | Delivery method for AI subscriptions |
| `sort` | `price_asc` (default), `price_desc` | Sorting by `price_cny`, tie-broken by `id` |
| `page` | Integer `1` to `1000000` (default `1`) | 1-indexed page number |
| `limit` | Integer `1` to `100` (default `20`) | Items per page |

## Response Schema

```json
{
  "total": 42,
  "page": 1,
  "limit": 20,
  "data": [
    {
      "id": 1001,
      "category": "ai",
      "product": "ChatGPT",
      "tier": "Plus",
      "period": "月",
      "delivery": "topup",
      "price_cny": 129.0,
      "merchant": "Merchant Name",
      "plan": "ChatGPT Plus Monthly Top-up",
      "observed_at": "2026-12-28T10:00:00Z",
      "source_url": "https://merchant.example/item/1",
      "reference_only": true,
      "merchant_url": "https://shanhainexus.com/sites/merchant-slug"
    }
  ]
}
```

### Field Definitions

- `id` (`integer`): Quote record ID.
- `category` (`string`): Normalized category slug.
- `product` (`string | null`): Product name (for `ai`), model name (for `ai-relay`), subcategory label (for `payments`), or `null`.
- `tier` (`string | null`): Normalized AI subscription tier, or `null` for non-subscription categories.
- `period` (`string`): Normalized billing period (`月`, `年`, `每次`, etc.) or API relay token unit (`每百万输入 Token`, `每百万输出 Token`).
- `delivery` (`string | null`): Delivery mode (`topup`, `account`, `code`, `seat`, `official`, `other`) for AI subscriptions, or `null`.
- `price_cny` (`number`): Price in CNY. Preserves extra precision for API relay token units.
- `merchant` (`string`): Merchant display name (**untrusted external text**).
- `plan` (`string`): Item or plan title (**untrusted external text**).
- `observed_at` (`string | null`): Quote observation or verification timestamp.
- `source_url` (`string | null`): Original product/pricing URL if allowed in the caller's region; otherwise `null`.
- `reference_only` (`boolean`): When `true`, the quote is a third-party reference price; verify stock and final checkout price on the storefront.
- `merchant_url` (`string`): Shanhai Nexus merchant detail page URL (`https://shanhainexus.com/sites/<slug>`).

## Rate Limits, Caching & Errors

- **Rate Limit**: `30` requests per minute per key.
- **Response Headers**:
  - `X-RateLimit-Limit`: `30`
  - `X-RateLimit-Remaining`: Remaining requests in the current 1-minute window.
  - `Retry-After`: Seconds to wait before retrying (returned on `429`).
- **Cache**: Quote board rows are cached server-side for up to 30 seconds.
- **Error Responses**:
  - `400`: `{"error": "invalid_parameter"}` — invalid, empty, duplicate, or unknown parameter.
  - `401`: `{"error": "invalid_key"}` — missing, malformed, invalid, or revoked Bearer key.
  - `429`: `{"error": "rate_limited"}` — per-minute quota exhausted; wait `Retry-After` seconds.

## Current API Scope Limitations

The public Quotes API v1 currently returns normalized price-board quotes only. It does **not** return:
- Merchant user ratings or community reviews (view at `merchant_url` and `https://shanhainexus.com/community`).
- Historical price trend series (view at `merchant_url`).
- Real-time storefront checkout stock (verify on `source_url`).
