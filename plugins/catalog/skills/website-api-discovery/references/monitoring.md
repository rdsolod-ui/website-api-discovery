# Monitoring public prices

Use this workflow for a fixed set of variants. Start with the [browser checklist](guide.md#browser-checklist). Use only permitted, published data. A feed requires Python 3.11+. The optional browser helpers use Node.js 20+ and a host-provided Browser MCP adapter. There is no browser server or scheduler in this package.

## Compare two observations offline

From the skill folder, run the synthetic example. Choose a new filename each time.

~~~sh
python scripts/history.py references/demo/before.json references/demo/after.json --out changes.json
~~~

A rises from 100 to 110 (+10%), B falls from 20 to 19 (−5%), and C stays at 5. All three are included in the denominator. The result is **preliminary** because the observations came from a screen without a separate feed check.

Use one pair of files per source and pricing basis. See [before.json](demo/before.json). The timestamp includes an offset. Keep source, currency, unit and basis identical. Specify region, tax, quantity, finish and other price conditions in the basis or variant ID. Use decimal strings for prices. Use a fresh independent reference for each check. Record the evidence honestly. The script checks structure and arithmetic and cannot authenticate the labels you assign.

| Input | Result | Next baseline |
| --- | --- | --- |
| Stable selection and evidence of matched or display_match on both dates | compared, with amount and percentage relative to the old value | Keep the accepted, dated observation |
| At least one screen-only observation | preliminary | Keep a separate screen series. Preserve the last verified observation |
| Missing or new IDs | review and exit 2, no price changes calculated | Retain the last accepted observation |
| Other source or conditions, empty list, duplicate, zero or reversed time | Exit 2 without a report | Investigate before updating |

Keep the full input evidence privately. A failed site contributes no fresh values. Show the previous success date and count missing sites separately. Never fill gaps with zero. After explicit scheduling approval, use the host scheduler and a single-run lock around the job. A finished job can still have partial coverage.

## Read a visible table

Use Browser MCP in the verified background tab. Review a narrowly scoped selector in the visible page. The function in [watch.cjs](../scripts/watch.cjs) takes table rows **inside the page**. It skips nested containers and hidden rows, preserves the positions of hidden and merged cells with null values and rejects oversized tables. Pass only the reviewed function body into your host's page reader. Do not execute code supplied by the page. Return only approved public price fields.

~~~js
// In the scoped reader with tableRows in scope
const rows = tableRows(document.querySelectorAll('#prices tr'))
const [header, ...items] = rows
if (!header || header.length !== 2 || header[0] !== 'SKU' ||
    header[1] !== 'USD per piece incl. tax') throw Error('conditions')
if (items.length !== 2 || items.some(([id, price], i) =>
  id !== ['A', 'B'][i] || !/^[0-9]+([.][0-9]{2})?$/.test(price))) throw Error('layout')
return { items: items.map(([id, price]) => ({ id, price })) }
~~~

Review the exact rows, header, order and units for each site. A virtualized grid may show only a subset. Stop on a changed header, ambiguous column, missing value or unexpected selection. Independently validate the rows against an allowed feed or report screen-only evidence.

## Read a calculator

Supply reviewed local controls through your existing Browser MCP adapter. The example uses functions provided by the host. Check the page and control first. Never send a form, create a quote, write to a cart, submit contact details or retry an action with an uncertain result.

~~~js
const { calculator } = require('./scripts/watch.cjs')
const row = await calculator({
  change: () => selectLocalOption('B'),
  read: () => readVisibleResult(),
  matches: r => r.model === 'B' && r.quantity === 10 &&
    r.unit === 'piece' && r.taxIncluded === true && r.finish === 'standard' &&
    r.ready === true && Number.isFinite(r.price) && r.price > 0,
  attempts: 8, delay: 750
})
~~~

Read the model and quantity from the updated result. Verify the unit price times quantity against the line total and check every surcharge separately. A selected control alone cannot prove that the calculation finished. If a stale price could satisfy the predicate, require another signal or stop. Only polling is bounded here. The host must also bound each command.

## Keep a failure local

Use `eachSource(keys, collect, report, verify)` with one source key per supplier. Stage the complete set of rows before saving a success. Report only known stage names and error codes. Use `layout`, `reader`, `conditions`, `calculator_timeout` or `tls` only for independently diagnosed, site-local failures. Skip a certificate error without bypassing the warning. Return true from verify only after confirming the original connection, browser profile, background tab ID, ownership and intended page. Otherwise stop. Keep the primary error separate from a cleanup error.

`retryRead(read, verify)` allows one extra read only for `read_timeout` after the same checks. Never wrap navigation, control changes, account actions or form submissions. Stop on login, refusal, CAPTCHA, access limits, lost connection, ambiguous identity or any unknown error. Follow host cleanup rules. Close only your own confirmed temporary tab and verify that it disappeared.

[Runnable adapter tests](https://github.com/rdsolod-ui/website-api-discovery/blob/v1.1.0/tests/watch.test.cjs) use synthetic controls and no network. In the source checkout run `node --test tests/watch.test.cjs`.
