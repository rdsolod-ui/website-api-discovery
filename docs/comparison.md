# Choosing a tool for a public catalog

For a buyer, the important question is often whether a particular product still costs the same. A successful download alone cannot answer that. A missing variant, a different unit or a rounded price can change the answer.

| Tool | Strongest fit | What happens on repeat reads | What to check |
| --- | --- | --- | --- |
| **Website API Discovery 1.1.0** | Fixed product codes, published lists and visible price controls | Feed reads and local comparisons use Python offline or over allowed HTTPS. Visible controls need Browser MCP and site-specific adapters. | The control must come independently from the storefront. The client cannot decide whether a tax basis or variant is comparable. |
| [Reverse API Engineer 0.17.0](https://github.com/kalil0321/reverse-api-engineer/releases/tag/v0.17.0) | Generating site-specific clients in multiple languages, including workflows with browser sessions | Generated clients can also run independently. Their behavior depends on the code produced. | Review execution privileges, captured data and generated files before running or sharing. |
| [Firecrawl JSON mode](https://docs.firecrawl.dev/features/llm-extract) | Turning rendered pages into structured data guided by a schema or prompt | Extraction runs through the configured service. [Self-hosting is available](https://github.com/firecrawl/firecrawl). | A valid schema does not establish agreement with a separate price list. Check deployment, privacy and cost requirements. |
| [Scrapy](https://docs.scrapy.org/en/latest/topics/selectors.html) | Custom crawlers and HTML extraction with CSS or XPath | A developer owns selectors, scheduling and [item pipelines](https://docs.scrapy.org/en/latest/topics/item-pipeline.html). | You can implement the same checks in a pipeline. Prefer this route for broader crawling or highly custom rules. |

This comparison concerns documented workflows, as reviewed on 2026-12-21. No cross-tool speed, price, accuracy or security benchmark was conducted.

## When a price comes from a calculator

A generated client can be useful for broader tasks. [Reverse API Engineer](https://github.com/kalil0321/reverse-api-engineer) focuses on that workflow. [Firecrawl](https://docs.firecrawl.dev/features/llm-extract) supports structured extraction. [Scrapy pipelines](https://docs.scrapy.org/en/latest/topics/item-pipeline.html) let developers define their own validation.

For fixed selections, version 1.1.0 includes [tested monitoring helpers](../plugins/catalog/skills/website-api-discovery/references/monitoring.md). They preserve column positions, poll for the requested model after one action and withhold a price comparison when IDs drift. The user supplies the control mapping and decides whether two offers have equivalent terms. A published list can supply independent evidence. A lone screen reading remains preliminary.

In a December 28 field check, a private adapter read a visible table and three calculator settings. Separately, 14 configurations were checked with and without a finishing charge against a published list. The totals agreed for all 28 cases. Matching prices within one supplier do not establish that another supplier uses the same components. The examples below use no supplier identifiers.

## Design decisions you can inspect

| Problem | Our approach | What it does not guarantee |
| --- | --- | --- |
| A session secret ends up in a shared client | No credentials option, HAR input or request-header templates. Only numeric paging parameters are supported. [Reader](../plugins/catalog/skills/website-api-discovery/scripts/sources.py) | The host agent has independent permissions. Review inputs and never use sensitive URLs, IDs or paths. |
| A second agent launches with wider access | Discovery stays in the current agent and its existing browser connection. The repeat client uses Python's standard library. | This package is not a sandbox. Browser MCP and the host must already be trusted. |
| A page is missing, duplicated or changed | Explicit page list, page hashes, unique selected IDs and strict field checks. [Comparison code](../plugins/catalog/skills/website-api-discovery/scripts/catalog.py) | The checks cover selected products. They cannot detect all omissions outside the selection. |
| Rounded displays look like price changes | Compare decimals exactly first. Report rounded matches separately only on explicit request. | A rounding match does not prove the vendor's underlying calculation. |
| A bad refresh replaces the last usable result | New directories only. A run without a screen control stays a candidate. [Behavior tests](../tests/test_catalog.py) | The operator chooses the previous report and controls its storage and retention. |

### Version matters

The [released RAE prompt](https://github.com/kalil0321/reverse-api-engineer/blob/v0.17.0/src/reverse_api/prompts/auto/system.md#L8) instructs the agent to embed captured credentials in the generated client. Its [Codex integration](https://github.com/kalil0321/reverse-api-engineer/blob/v0.17.0/src/reverse_api/codex_engineer.py#L303-L320) requests full access. Upstream has since [moved credentials to a separate file](https://github.com/kalil0321/reverse-api-engineer/pull/212) and [filtered inherited environment variables](https://github.com/kalil0321/reverse-api-engineer/pull/216). Check the version you use. These are source-level observations, not claims that a particular run leaked data.

## Field test

On 2026-12-21, a public industrial catalog displayed prices in whole currency units. Browser MCP provided a sample of 20 visible variants. The publisher also linked a downloadable spreadsheet. We paired variants by diameter, wall thickness, section count and length, with optional finishing excluded.

1. The client read 3,480 spreadsheet rows. The watchlist contained **20** products.
2. Strict comparison matched **16** exactly and stopped on **4** differences. No output folder was created by the failed validation.
3. Rechecking the same data with explicit half-up rounding to zero decimal places accounted for all four differences. The source prices retained their fractions.
4. A second anonymous download on the same day produced the same file hash and no changes among the 20 selected products.

This was a published spreadsheet check. It does not demonstrate use of a private endpoint, long-term stability, or completeness of the full catalog. No supplier data, customer data, browser traces, or site-specific recipes ship with the package. The public demo uses synthetic JSON.

[Back to installation](../README.md#install)
