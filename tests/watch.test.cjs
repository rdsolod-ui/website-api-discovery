'use strict'
const test = require('node:test')
const assert = require('node:assert/strict')
const { tableRows, retryRead, calculator, eachSource } =
  require('../plugins/catalog/skills/website-api-discovery/scripts/watch.cjs')

test('skip nested and hidden rows, retain missing column slots', () => {
  const block = { getClientRects: () => [1], querySelector: () => null }
  const cell = { ...block, rowSpan: 1, colSpan: 1, innerText: '  A\n B ' }
  const row = { ...block, cells: [cell, { ...cell, colSpan: 2 },
    { ...cell, getClientRects: () => [] }, cell] }
  assert.deepEqual(tableRows([row, { ...row, getClientRects: () => [] },
    { ...row, querySelector: () => row }]), [['A B', null, null, 'A B']])
  assert.throws(() => tableRows([row, row], 1), /table_limit/)
})

test('apply a configuration once and ignore the old price', async () => {
  let runs = 0
  const rows = [{ model: 'A', price: 4 }, { model: 'B', price: 7 }]
  const result = await calculator({ change: () => runs++, read: () => rows.shift(),
    matches: row => row.model === 'B' && row.price > 0, delay: 0 })
  assert.equal(runs, 1)
  assert.equal(result.price, 7)
})

test('bound polling, fail on stale results and never replay a failed action', async () => {
  let actions = 0
  let reads = 0
  const options = { change: () => actions++, read: () => reads++, matches: () => false,
    attempts: 2, delay: 0 }
  await assert.rejects(calculator(options), /calculator_timeout/)
  await assert.rejects(calculator({ ...options, attempts: 30 }), /bounds/)
  assert.deepEqual([actions, reads], [1, 2])
  await assert.rejects(calculator({ ...options, change: () => { throw Error('stop') } }), /stop/)
  assert.equal(reads, 2)
})

test('verify identity before one read retry, then stop', async () => {
  let calls = 0
  const fail = () => { calls++; throw Error('read_timeout') }
  await assert.rejects(retryRead(fail, () => false), /identity/)
  assert.equal(calls, 1)
  await assert.rejects(retryRead(fail, () => true), /read_timeout/)
  assert.equal(calls, 3)
  assert.equal(await retryRead(() => ++calls === 4 ? fail() : 7, () => true), 7)
})

test('only an isolated local error permits the next site', async () => {
  for (const [code, healthy, proceed] of [
    ['layout', true, true], ['tls', true, true], ['reader', false, false],
    ['access', true, false], ['ownership', true, false], ['connection_stop', true, false],
    ['unknown', true, false], ['robots', true, false]
  ]) {
    const seen = []
    const errors = []
    const run = eachSource(['one', 'two'], key => {
      seen.push(key)
      if (key === 'one') throw Error(code)
    }, (key, error) => errors.push([key, error.message]), () => healthy)
    if (proceed) await run
    else await assert.rejects(run)
    assert.deepEqual(seen, proceed ? ['one', 'two'] : ['one'])
    assert.deepEqual(errors, [['one', code]])
  }
})
