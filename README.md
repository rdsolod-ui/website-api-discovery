![Website API Discovery — three items checked against a public feed](docs/cover.png)

# Website API Discovery

[Русский](README.ru.md) · [Download v1.1.0](https://github.com/rdsolod-ui/website-api-discovery/releases/tag/v1.1.0) · [How it compares](docs/comparison.md) · [MIT](LICENSE)

**Check what customers see. Rerun the price check without an AI agent.**

Give Codex or Claude Code a public storefront and a shortlist of products. The skill uses your existing Browser MCP connection to find an approved source and read the visible prices. It gives you a small JSON recipe and a Python client you can run again.

The client reads anonymous JSON feeds and published CSV or Excel price lists. It has no login option, generates no site-specific executable code and needs no model for repeat reads. It saves prices only for the product codes you selected.

> **A real check caught a rounding issue.** Of 20 product variants, 16 matched exactly. Four web prices showed whole units while the spreadsheet retained fractions. The first run stopped. A second comparison with an explicit rounding rule explained all four, preserving the source amounts. [Field test and limits](docs/comparison.md#field-test)

## Monitor price changes

**Which products actually changed price?** Compare two dated lists with the same model, unit, tax and quantity. A missing model puts the comparison on hold. A source outage leaves its last good observation intact. Screen-only findings stay preliminary.

Try the synthetic example from a source checkout. It reports one increase (+10%), one decrease (−5%) and one unchanged price. Choose a new output file on each run.

~~~sh
cd plugins/catalog/skills/website-api-discovery
python scripts/history.py references/demo/before.json references/demo/after.json --out changes.json
~~~

For visible tables and dynamic calculators, the skill also includes optional Node.js 20+ helpers. The host supplies the Browser MCP adapter and reviewed selectors. The calculator helper applies an option once and waits for a matching result. A failed read can be retried once after identity checks. Screen checks still need the browser. The standalone Python zipapp reads feeds only. [Examples, limits and recovery](plugins/catalog/skills/website-api-discovery/references/monitoring.md)

## Install

For live discovery you need [Browser MCP](https://browsermcp.io/docs) with its extension and a connected browser. The client and demo need **Python 3.11+**, standard library only. Neither package installs a browser server, replaces your agent settings or schedules background jobs.

### Codex

Paste this into Codex with the built-in Skill Installer.

```text
$skill-installer install https://github.com/rdsolod-ui/website-api-discovery/tree/v1.1.0/plugins/catalog/skills/website-api-discovery
```

Alternatively, unpack [the skill ZIP](https://github.com/rdsolod-ui/website-api-discovery/releases/download/v1.1.0/website-api-discovery-1.1.0.zip) into `~/.agents/skills/`. The resulting file is `~/.agents/skills/website-api-discovery/SKILL.md`. Use one method and start a fresh session if needed.

### Claude Code

```text
/plugin marketplace add rdsolod-ui/website-api-discovery
/plugin install catalog-check@website-api-discovery
```

Invoke `/catalog-check:website-api-discovery`. For a standalone skill, unpack the same skill ZIP into `~/.claude/skills/` and invoke `/website-api-discovery` instead. Choose one installation method. See [Claude Code skills](https://code.claude.com/docs/en/skills).

#### Without Git on Windows

If Claude Code cannot find Git, download [the plugin ZIP](https://github.com/rdsolod-ui/website-api-discovery/releases/download/v1.1.0/catalog-check-1.1.0.zip). In its download directory, start a session with the plugin.

```sh
claude --plugin-dir ./catalog-check-1.1.0.zip
```

For a persistent local install, download [the tagged source ZIP](https://github.com/rdsolod-ui/website-api-discovery/archive/refs/tags/v1.1.0.zip), extract it and rename its top-level folder to `catalog-source`. Run these commands from its parent directory. Keep the source folder in place.

```sh
claude plugin marketplace add ./catalog-source
claude plugin install catalog-check@website-api-discovery
claude plugin details catalog-check
```

### Claude custom skills

Use the **skill ZIP** in a [compatible Claude environment](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills). Uploading a ZIP does not give a hosted chat access to your local Chrome. Live discovery requires a host with the Browser MCP tool. For local use with Chrome, choose Codex or Claude Code.

## Ask for a check

```text
Use $website-api-discovery on <public catalog URL>. Compare the visible
single-unit prices of <product codes> with the published feed. Report
missing products and rounding separately. Leave me the recipe and a
command to repeat the read. Do not use any account or send a form.
```

The agent should find the publisher's export first, match comparable variants and record independent screen values. A JSON response is useful only if the site permits this read. If there is no suitable feed, the skill stops and explains the gap.

## Try it in a minute

From the [skill folder](plugins/catalog/skills/website-api-discovery) run the following command. The three products are fictitious and all inputs are local. On Windows you can use `py -3` in place of `python`.

```sh
python -B scripts/catalog.py references/demo/recipe.json --input references/demo/page1.json --input references/demo/page2.json --screen references/demo/screen.json --out first-check
```

Open `first-check/items.csv` or `first-check/report.json`. Expect three exact matches from two pages. Repeat with a fresh output folder. A second run against the same folder stops before writing.

| Status | What you can conclude |
| --- | --- |
| `matched` | Every selected price equals the supplied screen value. |
| `display_match` | An explicit rounding rule explains the listed differences. The output still contains the original prices. |
| `candidate` | A read succeeded without independent screen evidence. |
| `stopped` | Investigate the input, access or mismatch. Keep the previous result. |

## Repeat without an agent

Download [the Python client](https://github.com/rdsolod-ui/website-api-discovery/releases/download/v1.1.0/catalog-1.1.0.pyz) and check [SHA256SUMS](https://github.com/rdsolod-ui/website-api-discovery/releases/download/v1.1.0/SHA256SUMS). Replace the example host and paths with your own reviewed source. The previous report must be a matched run of the same recipe.

```sh
python catalog-1.1.0.pyz recipe.json --allow-host example.org --previous first-check/report.json --out next-check
```

Without a fresh `--screen` file this reports a candidate and price changes. It cannot verify what users see today. The source can change its data, access rules or fields at any time.

## When to use it

This skill suits a fixed list of public product codes and positive unit prices. It deliberately leaves full-site crawling, arbitrary HTML extraction, authenticated endpoints, account automation and private data to other workflows. For broader extraction see the [comparison with Reverse API Engineer, Firecrawl and Scrapy](docs/comparison.md).

The browser and your AI provider still handle discovery under their own settings. Review all source paths, site terms, units, region, tax and inputs. No tool can infer permission or guarantee a complete catalog from a sample. [Security boundaries](SECURITY.md) · [Recipe reference](plugins/catalog/skills/website-api-discovery/references/guide.md)

## Verify or build

```sh
python -B -m unittest discover -s tests -v
node --test tests/watch.test.cjs
python -B scripts/package.py dist
```

The packager uses a fixed file list and writes a new directory. The release includes a portable skill ZIP, a Claude Code plugin ZIP, a Python zipapp and checksums. [Release notes](CHANGELOG.md)
