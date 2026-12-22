import assert from 'node:assert/strict'
import { once } from 'node:events'
import { createServer } from 'node:http'
import { pathToFileURL } from 'node:url'

const job = 'L7'
const route = '/labels/' + job
const scenarios = new Map([
  ['printed', { id: job, state: 'printed' }],
  ['queued', { id: job, state: 'queued' }],
  ['rejected', { id: job, state: 'rejected' }],
  ['wrong-id', { id: 'L8', state: 'printed' }],
  ['unavailable', null]
])

// A failed lookup leaves the original operation open for reconciliation.
export async function readReceipt(url, expectedId, request = fetch) {
  if (typeof expectedId !== 'string' || !expectedId.trim()) return 'unknown'
  try {
    const response = await request(url, {
      method: 'GET', redirect: 'error', cache: 'no-store', signal: AbortSignal.timeout(5000)
    })
    if (response.status !== 200) return 'unknown'
    const receipt = await response.json()
    if (receipt?.id !== expectedId) return 'unknown'
    return ['printed', 'queued', 'rejected'].includes(receipt.state) ? receipt.state : 'unknown'
  } catch {
    return 'unknown'
  }
}

export async function runTrial(scenario) {
  if (!scenarios.has(scenario)) throw Error('Unknown fixture.')
  const client = new AbortController()
  const requests = []
  let recorded
  const server = createServer((req, res) => {
    requests.push(req.method + ' ' + req.url)
    if (req.url !== route) return res.writeHead(404).end()
    if (req.method === 'POST') {
      recorded = scenarios.get(scenario)
      // Synchronize the simulated Stop click with the write, before any reply.
      client.abort()
      return
    }
    if (req.method !== 'GET') return res.writeHead(405).end()
    if (!recorded) return res.writeHead(503).end()
    res.writeHead(200, { 'Content-Type': 'application/json' }).end(JSON.stringify(recorded))
  })

  server.listen(0, '127.0.0.1')
  await once(server, 'listening')
  try {
    const url = 'http://127.0.0.1:' + server.address().port + route
    const signal = AbortSignal.any([client.signal, AbortSignal.timeout(5000)])
    await assert.rejects(fetch(url, { method: 'POST', signal, redirect: 'error' }), { name: 'AbortError' })
    // The status read needs a fresh signal because the write's signal stays aborted.
    const state = await readReceipt(url, job)
    return { state, requests }
  } finally {
    const closed = once(server, 'close')
    server.close()
    server.closeAllConnections()
    await closed
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  for (const scenario of scenarios.keys()) {
    const { state } = await runTrial(scenario)
    console.log(scenario + ' | AbortError | ' + state)
  }
}
