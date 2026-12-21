# Security boundaries

This is a local skill for approved, public catalog data. Use a supported, patched Python runtime and a trusted Browser MCP installation. The distribution has no install-time commands, hooks, model SDK, telemetry or scheduled tasks. Its Python program does not read the browser profile or send request credentials.

## Before reading a feed

- Review the hostname, every path, product IDs and permissions. Use a directory you control. Never run someone else's recipe blindly. A GET can have side effects on a badly designed service. Numeric query restrictions cannot prove semantics.
- Keep browser activity on public pages. A browser connected to an existing profile can still send its own cookies. The host and model provider can see tool results. Never collect account traffic, sensitive URLs or private fields.
- The client uses one exact, explicitly supplied hostname, verified HTTPS on port 443, DNS address checks, IP pinning and no redirects. It does not use environment proxies. The host may see your IP and requested paths. Where direct network use is prohibited, use permitted local files only.
- Only the selected IDs and prices enter the item list. Check all operator-provided strings before distribution. Input filters cannot identify every sensitive string. Keep source files, recipes, controls and reports outside Git.
- Strictly limit input sizes. Use trusted files. The XLSX reader parses specific XML parts without extracting files or evaluating formulas. It does not provide a general sandbox for hostile archives.
- A report is local evidence, not a signed assertion. The screen and previous report are supplied by the operator. Verify collection time, unit and region yourself. An interrupted disk write can leave a partial new directory. Discard incomplete runs.

## Reports

Use GitHub's private vulnerability reporting option when enabled. Otherwise open an issue requesting a private channel without sharing exploit details, raw logs, URLs, captures or credentials. Include only the affected version and a short, non-sensitive description.
