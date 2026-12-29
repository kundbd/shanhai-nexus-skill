# Changelog

All notable changes to `shanhai-nexus-skill` will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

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
