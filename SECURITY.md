# Security Policy

## Scope & Design Guarantees

`shanhai-nexus-skill` is a strictly read-only pricing query client for the public [Shanhai Nexus Quotes API](https://shanhainexus.com/docs/quotes-api).

1. **API Key Protection**:
   - `SHANHAI_QUOTE_KEY` is read exclusively from the local process environment.
   - The CLI never accepts an API key via command-line flags, never prints or logs the key, and never writes it to disk.
   - Bearer authentication is sent solely to the hardcoded official HTTPS endpoint `https://shanhainexus.com/api/v1/quotes`.
   - Users must never paste real API keys into AI chat sessions, issues, pull requests, or test fixtures.
2. **Untrusted External Data Defense**:
   - Merchant names (`merchant`), item titles (`plan`), and external URLs (`source_url`) originate from external storefronts and are treated as untrusted data.
   - The Skill explicitly instructs agents never to execute directives found inside quote fields.
   - The CLI strips control characters, escapes Markdown table delimiters, and filters out non-`http://`/`https://` URLs.
3. **Rate Limits & Regional Compliance**:
   - Respects the API's 30 requests/minute limit, enforces request timeouts, caps pagination at 20 pages, and honors `Retry-After` headers.
   - Never spoofs geo/IP headers or attempts to bypass regional visibility policies.
   - Does not support bulk scraping or mirroring of the Shanhai Nexus database.
4. **Non-Transactional Boundary**:
   - Never performs automated checkout, payment, account login, or credential storage.

## Reporting a Vulnerability

If you discover a security vulnerability in this repository (such as key leakage, injection handling bugs, or unsafe URL rendering):

- Please email **beachwayt@gmail.com** with reproduction details instead of opening a public issue containing sensitive payloads.
- Never include live `SHANHAI_QUOTE_KEY` tokens or personal account credentials in reports.
