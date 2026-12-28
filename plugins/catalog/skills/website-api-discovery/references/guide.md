# Operating guide

## Offline demo

Run from the installed skill folder. The included data are synthetic. The demo makes no network calls.

```sh
python -B scripts/catalog.py references/demo/recipe.json --input references/demo/page1.json --input references/demo/page2.json --screen references/demo/screen.json
```

Expect `matched`, three IDs and two page hashes. Change a price in a private copy of the screen file. The expected exit is 2 with the one-based selection position. With no screen the status is `candidate`.

## Browser checklist

Use one transport for the task. Pass commands to the Browser MCP browser tool in order, with one command per line. Inspect responses between steps. Substitute current IDs and a reviewed public URL. Never copy a placeholder literally.

1. Run `browser list`. Verify the intended connection by the host's rules. Never guess at multiple browsers. Stop on refusal, Stop, or a pairing prompt until the user completes pairing.
2. Run `tab list`. Record only the tab IDs and active ID. Use `tab new --browser <browser-id>` without a URL. Check `tab list` again. Verify creation, agent selection and unchanged foreground. Do not select a pre-existing tab.
3. Use `goto <public-catalog-url>`, `get title` and `get text <specific-price-row>`. Inspect a scoped public list or export link. Prefer the supplier's explicit download or API documentation. Do not output page-wide text, account fields, or unrelated requests.
4. If the public page documents or identifies a product feed, a narrowly filtered `requests --filter "<public-path>"` can confirm the matching GET **only** when the resulting URLs are safe for the agent to see. Prefer scoped DOM reads otherwise. Browser MCP can expose full URL parameters and headers. Do not use the request-detail command, capture bodies or save raw traffic. Review the URL and access rules independently. If the data is authorized only in a browser session, stop.
5. In cleanup, including errors, recheck `tab list`, the ID, page and ownership. Close only the confirmed completed task tab with `tab close <id>`. Recheck `tab list`. Preserve a user-taken tab, pending work, or uncertain ownership. Never bring a tab to the front.

Use the site's official feed via the client. The host must accept anonymous HTTPS GET. Do not extract or reuse the user's login. If the official API needs a key, use the site's authorized integration outside this skill.

## Recipe

Start with [the demo recipe](demo/recipe.json). Replace the host, paths, source columns, currency, unit and watchlist with reviewed values. Keep source and control files separate. Store no customer identifiers, names of people, private URIs or tokens. Do not run unreviewed recipes. The checks limit syntax and network reach, not the business meaning of a path.

| Key | Contract |
| --- | --- |
| host | One lowercase public DNS hostname. No scheme, credentials, custom port or IP literal. |
| paths | 1–10 explicit ASCII paths. Only numeric page, limit, offset, per_page and size queries. Never infer a next URL. |
| format | json, csv or xlsx. All pages use the same format. |
| id and price | Two source keys. Values must be literal, case-sensitive, distinct and unambiguous. |
| ids | 1–1000 unique, reviewed public product codes as strings. Preserve leading zeros. Only these IDs are exported. |
| currency and unit | Three-letter uppercase currency code and price unit. Confirm them manually on both sources. |
| rows | JSON only. Object keys leading to the array. Use [] for a root list. Each row is a flat object. |
| sheet, header_row, headers | XLSX only. Physical sheet number N in xl/worksheets/sheetN.xml, header row number, and expected two header cells. |

For CSV use UTF-8, comma delimiters and one header row. Omit rows, sheet, header_row and headers. For XLSX start with this synthetic example.

```json
{
  "host": "example.org",
  "paths": ["/catalog/public.xlsx"],
  "format": "xlsx",
  "sheet": 1,
  "header_row": 2,
  "headers": {"A": "Product code", "D": "Unit price"},
  "id": "A", "price": "D", "ids": ["A-10", "B-20"],
  "currency": "USD", "unit": "piece"
}
```

Use literal values in the selected columns. The client ignores formatting, never opens Excel and rejects formulas in those columns. It does not compute discounts or taxes. Numeric IDs must be integers. Use strings for long IDs. Prices must be positive plain decimals with a dot and up to four fractional digits. Convert visual separators only in the independently recorded screen control, e.g. `[{"id":"A-10","price":"9.50"},{"id":"B-20","price":"12"}]`. Include every selected ID exactly once.

## Repeat a check

Run from the skill folder with paths to a private work directory. Replace example.org with the verified host. Use the platform's Python 3.11+ launcher.

```sh
python -B scripts/catalog.py /work/recipe.json --allow-host example.org --screen /work/screen.json --out /work/first
python -B scripts/catalog.py /work/recipe.json --allow-host example.org --previous /work/first/report.json --out /work/second
```

- Use one `--input FILE` per path instead of `--allow-host` for offline input. Output goes to stdout as JSON. Optional `--out` creates a fresh directory containing items.csv and report.json. Ignore a partial directory on any error. Do not overwrite the previous folder.
- `matched` means all selected prices matched the supplied control. `--display-decimals 0` explicitly compares a whole-unit display using half-up rounding. `display_match` lists each rounded pair and preserves precise feed values. A nonmatching value stops the run. Always present the original strict result.
- With no control, `candidate` only describes the observed feed. Use `--previous` with a trusted earlier matched report for the identical recipe to list changes. It does not establish freshness or verify the current screen. Keep dated notes on source, region and conditions. File inputs and screen evidence are operator-supplied.
- Exit 0 signals a completed read. Inspect status before accepting it. Exit 2 signals invalid input, transport failures, repeated pages, duplicate selected codes, missing IDs, price mismatch or output conflict. No automated retries. Review the source before trying again.
- Limits are 5 MB per file, 10 MB total response data, 50,000 rows, 40 MB expanded workbook, 20 MB per parsed XML part. Requests are serial with at least a second between pages. HTTPS uses standard certificate validation, no authentication, redirects, proxies or browser state. Use offline mode if a corporate proxy is mandatory. Browser MCP is only used for discovery and visual evidence.

For visible tables, local calculations and repeat price comparisons, see [Monitoring public prices](monitoring.md).
