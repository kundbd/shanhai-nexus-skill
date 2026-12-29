# Changelog

All notable changes to `shanhai-nexus-skill` will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.1] - 2026-12-29

### Fixed
- Raised default pagination cap for `analyze` and `relay-cost` from 10 pages (1,000 quotes) to 25 pages (2,500 quotes) with a configurable `--max-pages` ceiling up to 60 pages (6,000 quotes), enabling complete market analysis of high-volume categories such as ChatGPT Plus monthly top-up.
- Added snapshot integrity guards during multi-page pagination: detects cross-page duplicate quote IDs, mid-pagination `total` drift, and unexpected empty pages so shifted or incomplete datasets are never reported as complete market statistics.
- Added proactive per-minute rate-limit pacing using `X-RateLimit-Remaining` alongside `Retry-After` handling on HTTP 429.

### Added
- `--distinct-merchants` mode on `compare` / `search` to return top N unique merchants per comparable bucket (lowest valid quote for `price_asc`, highest for `price_desc`), auto-paginating as needed while preserving backward-compatible raw quote listing by default.
- Stable merchant identity resolution (`merchant_url` / full shop path) that never collapses distinct storefronts sharing a platform domain (e.g., `/shop/<id>`).
- Request count and elapsed time reporting in `analyze`, `relay-cost`, and `--distinct-merchants` outputs.
- Regression tests covering 1,607-quote 17-page statistics, max-page truncation, cross-page duplicates / total drift, multi-SKU merchants, shared-domain distinct shops, and fewer-than-requested merchant counts.

## [1.0.0] - 2026-12-29

### Added
- Standard Agent Skill package at `skills/shanhai-nexus/` compatible with Agent Skills specification, OpenAI Codex, and Google Antigravity.
- Zero-dependency Python 3.10+ CLI client (`skills/shanhai-nexus/scripts/shanhai_quotes.py`) for `GET https://shanhainexus.com/api/v1/quotes`.
- `compare` / `search` subcommand with strict filtering, Chinese/English parameter aliases, and per-bucket grouping to avoid mixing incompatible subscription tiers, periods, or delivery modes.
- `analyze` subcommand with full pagination, completeness verification, min/max/mean/median/Q1–Q3 statistics, deduplicated merchant counts, and target price comparison (`--compare-price`).
- `relay-cost` subcommand for monthly AI API relay bill estimation strictly pairing input and output per-1M token rates per merchant, model, and pricing scheme.
- `check` subcommand for safe environment verification without exposing secrets.
- Offline `--demo` mode with clearly labeled synthetic sample dataset (`skills/shanhai-nexus/assets/sample-quotes.json`).
- API contract and query parameter reference docs (`skills/shanhai-nexus/references/`).
- Bilingual Chinese and English documentation, reproducible examples, unit test suite, and GitHub Actions CI.
