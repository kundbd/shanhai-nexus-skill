# Contributing to `shanhai-nexus-skill`

Thank you for your interest in improving the Shanhai Nexus Agent Skill!

## Principles

1. **Stay Aligned with the Public API Contract**: Only use documented endpoints, query parameters, and response fields from <https://shanhainexus.com/docs/quotes-api>.
2. **Keep Zero Third-Party Runtime Dependencies**: `skills/shanhai-nexus/scripts/shanhai_quotes.py` must run on standard Python 3.10+ across Windows, Linux, and macOS without `pip install`.
3. **Keep `skills/shanhai-nexus/` Self-Contained**: The skill folder must remain copy-paste installable with no dependency on files outside `skills/shanhai-nexus/`.
4. **Protect Secrets**: Never commit real `SHANHAI_QUOTE_KEY` values, personal cookies, or production database dumps. Use synthetic fixtures in `tests/` and `assets/`.
5. **Respect Licensing Boundaries**: Contributions to this repository are licensed under the MIT License. Do not copy source-available code from the main `shanhai-nexus` web application into this repository.

## Running Tests Locally

```bash
python -m unittest discover -s tests -v
```

## Pull Request Checklist

- [ ] `python -m unittest discover -s tests -v` passes
- [ ] `skills/shanhai-nexus/SKILL.md` frontmatter remains valid under the Agent Skills specification
- [ ] Offline `--demo` commands execute cleanly in both `markdown` and `json` formats
- [ ] Documentation (`README.md` / `README.en.md`) updated when CLI flags or behavior change
