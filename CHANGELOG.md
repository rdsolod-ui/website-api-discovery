# Changelog

## 1.1.0 — 2026-12-28

- Compare dated local observations with decimal arithmetic and explicit evidence levels. Report changed selections for review.
- Read visible table rows, poll for the selected calculator result, and isolate local failures after a host identity check. Node.js helpers are optional.
- Include synthetic fixtures, offline tests and guidance for Codex and Claude Code. The feed-only Python zipapp remains compatible.

## 1.0.1 — 2026-12-21

- Ship the MIT license at the Claude plugin root and declare it in the plugin manifest. Standalone directory validation can identify the license even outside a Git checkout.
- Document two ways to load the plugin without a Git executable in Claude Code.
- The reader, checks and skill instructions are unchanged.

## 1.0.0 — 2026-12-21

- First release for Codex and Claude Code with a portable Claude skill ZIP.
- Discover public price sources via Browser MCP. Repeat reads with Python 3.11+.
- Check selected product IDs in JSON, CSV and XLSX. Report exact and rounded matches separately.
- Compare a new read with a prior matched report and keep the prior output intact.
- Includes a two-page offline example, tests, a standalone Python client and reproducible release archives.
