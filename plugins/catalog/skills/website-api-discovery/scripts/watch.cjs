'use strict'

// This function runs inside the reviewed page reader. It has no closure or I/O.
// Pass an already scoped, visible set of <tr> elements.
function tableRows (rows, limit = 500) {
  const values = [];
  for (const tr of rows) {
    if (!tr.getClientRects().length || tr.querySelector('tr')) continue;
    if (values.length >= limit || tr.cells.length > 64) throw Error('table_limit');
    const cells = Array.from(tr.cells, cell => {
      if (!cell.getClientRects().length || cell.colSpan !== 1 || cell.rowSpan !== 1) return null;
      return cell.innerText.trim().replace(/\s+/g, ' ')
    });
    // Keep column positions. A caller must reject a null in any required column.
    values.push(cells)
  }
  return values
}

// Only reads are retried. A caller must establish the same authorized
// background tab, connection and expected page before allowing a second read.
async function retryRead (read, verify) {
  try {
    return await read()
  } catch (error) {
    if (error.message !== 'read_timeout') throw error
    if (await verify() !== true) throw Error('identity')
    return read()
  }
}

// Supply a reviewed, local, non-submitting control. Never retry its action.
async function calculator ({ change, read, matches, attempts = 8, delay = 750 }) {
  if (!Number.isInteger(attempts) || attempts < 1 || attempts > 20 ||
      !Number.isInteger(delay) || delay < 0 || delay > 5000) throw Error('bounds')
  await change()
  for (let i = 0; i < attempts; i++) {
    if (i) await new Promise(resolve => setTimeout(resolve, delay))
    const row = await read()
    if (matches(row) === true) return row
  }
  throw Error('calculator_timeout')
}

// Unknown failures stop the batch. The caller must explicitly confirm that
// the session is healthy and the error is limited to this one source.
async function eachSource (keys, collect, report, verify) {
  const local = new Set(['layout', 'conditions', 'calculator', 'calculator_timeout',
    'read_timeout', 'reader', 'tls', 'page', 'navigation', 'robots_unreadable', 'delay'])
  for (const key of keys) {
    try {
      await collect(key)
    } catch (error) {
      await report(key, error)
      if (!local.has(error.message)) throw error
      if (await verify(key) !== true) throw Error('identity')
    }
  }
}

module.exports = { tableRows, retryRead, calculator, eachSource }
