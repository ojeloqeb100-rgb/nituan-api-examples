import { pathToFileURL } from 'node:url'

export async function checkModel(id, key, request = fetch) {
  if (!id || /\s/.test(id)) throw Error('Pass one exact model ID.')
  if (!key?.trim()) throw Error('Set NITUAN_API_KEY in your environment.')

  let response
  try {
    response = await request('https://api.nituan.cc/v1/models', {
      headers: { Authorization: `Bearer ${key}` },
      redirect: 'error', signal: AbortSignal.timeout(15000)
    })
  } catch {
    throw Error('Catalog request failed. Check connectivity and try later.')
  }
  if (!response.ok) throw Error(`Catalog returned HTTP ${response.status}.`)
  const body = await response.json().catch(() => null)
  if (!Array.isArray(body?.data) || body.data.some(row => typeof row?.id !== 'string')) {
    throw Error('Unexpected catalog format.')
  }
  return body.data.some(row => row.id === id)
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    const id = process.argv.length === 3 ? process.argv[2] : null
    const listed = await checkModel(id, process.env.NITUAN_API_KEY)
    console.log(listed ? 'Exact ID listed. Generation not tested.' : 'Exact ID not in this catalog.')
    process.exitCode = listed ? 0 : 1
  } catch (error) {
    console.error(error.message)
    process.exitCode = 2
  }
}
