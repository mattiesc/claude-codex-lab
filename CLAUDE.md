# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Purpose

Test environment for Claude Code × Codex integration. Used to validate the automated code review loop between Claude and OpenAI Codex.

## Commands

### Code Review with Codex
```bash
/codex-review
```
Triggers the automated review loop: Claude exports changes → Codex reviews in read-only sandbox → iterate until approved.

### Run Codex Directly (manual)
```bash
codex exec -m gpt-5.5 -s read-only "Review this code for security and performance issues"
```

### Test the integration
```bash
python src/example.py
```

## Architecture

```
claude-codex-lab/
├── src/           # Source code for testing reviews
├── tests/         # Test files
└── reviews/       # Stored review outputs from Codex
```

## Review Workflow

1. Claude writes or modifies code
2. Invoke `/codex-review` to trigger Codex audit
3. Codex returns VERDICT: APPROVED or VERDICT: REVISE
4. If REVISE: Claude addresses issues and re-submits (max 5 rounds)
5. Final audit runs in fresh session to catch systemic issues

## Integration Notes

- Codex reviewer always runs in `read-only` sandbox mode
- Review outputs stored in `/tmp/codex-verdict-*.md` and `/tmp/codex-audit-*.md`
- Use `--sandbox read-only` flag to prevent reviewer from modifying files
