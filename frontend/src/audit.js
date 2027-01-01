// Talks to the API, and turns a result into words and colours.

// True on the public website, false when it runs on this computer.
export const ONLINE = !['localhost', '127.0.0.1'].includes(window.location.hostname)
const ONLINE_LIMIT = 4.5 * 1000 * 1000

async function post(path, fields) {
  const body = new FormData()
  for (const [key, value] of Object.entries(fields)) {
    if (Array.isArray(value)) {
      for (const item of value) body.append(key, item)
    } else if (value) body.append(key, value)
  }
  const size = [...body.values()].reduce((sum, item) => sum + (item.size || 0), 0)
  if (ONLINE && size > ONLINE_LIMIT) {
    throw new Error('The online version accepts up to 4.5 MB at a time. Use a smaller file, or run TRUSTCHAIN on your computer.')
  }
  const offline = ONLINE
    ? 'The online scanner did not answer. Wait a minute and try again.'
    : 'The scanner is not running. Start the Python server and try again.'
  let reply
  try {
    reply = await fetch(path, { method: 'POST', body })
  } catch {
    throw new Error(offline)
  }
  const data = await reply.json().catch(() => null)
  if (!reply.ok) {
    throw new Error(typeof data?.detail === 'string' ? data.detail : offline)
  }
  return data
}

export const scanFile = (file, preferences, hash) => post('/api/audit', {
  file, expected_hash: hash, preferences: JSON.stringify(preferences),
})

export const scanZip = (file, preferences) => post('/api/audit/zip', {
  file, preferences: JSON.stringify(preferences),
})

export const scanBatch = (files, preferences) => post('/api/audit/batch', {
  files, preferences: JSON.stringify(preferences),
})

function saveBlob(blob, name) {
  const url = URL.createObjectURL(blob)
  Object.assign(document.createElement('a'), { href: url, download: name }).click()
  setTimeout(() => URL.revokeObjectURL(url), 2000)
}

const baseName = results => results.length === 1
  ? results[0].filename.split('/').pop().replace(/\.[^.]+$/, '')
  : 'all-files'

export async function downloadPdf(results) {
  const ids = results.slice(0, 200).map(r => `id=${encodeURIComponent(r.file_id)}`)
  const reply = await fetch(`/api/report.pdf?${ids.join('&')}`).catch(() => null)
  if (!reply?.ok) {
    throw new Error(reply?.status === 404
      ? 'The scanner was restarted, so this result is gone. Scan the file again to get the PDF.'
      : 'The PDF could not be made. Try again in a minute.')
  }
  saveBlob(await reply.blob(), `trustchain-${baseName(results)}.pdf`)
}

export function downloadJson(results) {
  const data = results.length === 1 ? results[0] : results
  saveBlob(
    new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' }),
    `trustchain-${baseName(results)}.json`)
}

const TONES = { Verified: 'ok', 'Needs review': 'warn', Suspicious: 'bad' }
export const toneOf = result => TONES[result.verdict] || 'none'
export const verdictName = result =>
  result.verdict === 'Insufficient evidence' ? 'Not enough evidence' : result.verdict

export const AI_LABELS = {
  declared_ai: 'Declared by the file', ai_traces: 'AI tool traces found', likely_ai: 'Likely AI', unclear: 'Unclear',
  likely_not_ai: 'Likely not AI', not_assessed: 'Not checked',
}

export const percent = value => `${Math.round(value * 100)}%`
// A model is never fully certain, so never show 0% or 100%.
export const likelihood = value => percent(Math.min(0.99, Math.max(0.01, value)))

// The four checks, each with a short value, a sentence and a colour.
export function checksOf(result) {
  const c2pa = result.c2pa_result
  const ai = result.ai_result
  const flags = result.rule_flags
  const signature = {
    valid: c2pa.signer_trusted ? ['Valid', 'ok'] : ['Unknown signer', 'warn'],
    invalid: ['Broken', 'bad'],
    absent: ['None', 'none'],
    unsupported: ['Not possible', 'none'],
    error: ['Could not read', 'none'],
  }[c2pa.status] || ['Not checked', 'none']
  const hash = {
    match: ['Match', 'ok', 'The file is identical to the trusted copy.'],
    mismatch: ['Changed', 'bad', 'The file is different from the trusted copy.'],
    invalid_reference: ['Bad hash', 'none', 'The hash you gave is not a valid SHA-256 code.'],
  }[result.integrity_result.status]
    || ['No hash', 'none', 'No trusted hash was given to compare with.']
  const score = ai.ai_likelihood
  const declared = result.ai_origin === 'declared_ai'
  const strong = flags.some(flag => flag.severity !== 'low')
  let traces = ['None', 'ok']
  if (result.rule_status !== 'success') traces = ['Not checked', 'none']
  else if (flags.length) traces = [`${flags.length} found`, strong ? 'bad' : 'warn']

  return [
    { id: 'signature', name: 'Digital signature', value: signature[0], tone: signature[1], detail: c2pa.reason },
    { id: 'hash', name: 'Trusted hash', value: hash[0], tone: hash[1], detail: hash[2] },
    {
      id: 'ai',
      name: 'AI content',
      tone: declared ? 'bad' : { likely_ai: 'bad', unclear: 'warn', likely_not_ai: 'ok' }[ai.label] || 'none',
      value: declared ? 'Says AI' : score == null ? 'Not checked' : `${likelihood(score)} AI`,
      detail: declared
        ? `The file itself says AI was used.${score == null ? '' : ` The model estimate alone is ${likelihood(score)}.`}`
        : ai.reason,
    },
    {
      id: 'traces', name: 'AI tool traces', value: traces[0], tone: traces[1],
      detail: flags.length
        ? flags.map(flag => flag.reason).join(' ')
        : 'No known AI tool names, settings or phrases were found.',
    },
  ]
}
