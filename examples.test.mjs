import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { test } from 'node:test'
import { checkModel } from './model-check.mjs'

function budget(...args) {
  return spawnSync(process.execPath, ['budget.mjs', ...args], {
    cwd: import.meta.dirname, encoding: 'utf8'
  })
}

test('the fifth extra render reverses the savings', () => {
  assert.match(budget(12, 3, 4, 6, 15).stdout, /Savings: USD 0\.03\s*$/)
  assert.match(budget(12, 3, 5, 6, 15).stdout, /Savings: USD -0\.12\s*$/)
  assert.equal(budget(3, 2, 0, 5, 15).stdout.trim(), 'Direct: USD 0.45 | Draft first: USD 0.45 | Savings: USD 0.00')
})

test('reject impossible selection counts and missing or zero prices', () => {
  for (const args of [[3,4,0,6,15], [12,3,0,6], [12,3,0,0,15]]) {
    assert.notEqual(budget(...args).status, 0)
  }
})

test('exact catalog match only, with no generation call', async () => {
  const catalog = async (url, options) => {
    assert.equal(url, 'https://api.nituan.cc/v1/models')
    assert.equal(options.method ?? 'GET', 'GET')
    assert.equal(options.redirect, 'error')
    assert.equal(options.headers.Authorization, 'Bearer fixture')
    return Response.json({ data: [{ id: 'example-v2' }] })
  }
  assert.equal(await checkModel('example-v2', 'fixture', catalog), true)
  assert.equal(await checkModel('example', 'fixture', catalog), false)
})

test('failed requests never look like an absent ID or echo the key', async () => {
  await assert.rejects(checkModel('model', ''), /NITUAN_API_KEY/)
  for (const status of [401, 429]) {
    const request = async () => new Response('fixture', { status })
    await assert.rejects(checkModel('model', 'fixture', request), { message: `Catalog returned HTTP ${status}.` })
  }
  for (const body of ['not JSON', '{}', '{"data":[{}]}']) {
    await assert.rejects(checkModel('model', 'fixture', async () => new Response(body)), /catalog format/)
  }
  const failed = async () => { throw Error('fixture') }
  await assert.rejects(checkModel('model', 'fixture', failed), { message: 'Catalog request failed. Check connectivity and try later.' })
})
