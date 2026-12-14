const labels = {
  sha256: 'SHA-256 Fingerprint',
  metadata: 'Metadata',
  policy_assessment: 'Policy Assessment',
  c2pa_assessment: 'C2PA Assessment',
  ai_detection: 'AI Detection',
  trust_scoring: 'Trust Scoring',
  not_assessed: 'Not Assessed',
  invalid_reference: 'Invalid Reference',
  match: 'Match',
  mismatch: 'Mismatch',
  partial: 'Partial',
  success: 'Successful',
  rejected: 'Rejected',
  error: 'Error',
  insufficient_evidence: 'Insufficient Evidence',
  c2pa: 'C2PA',
  ai: 'AI',
}

const metadataLabels = {
  title: 'Embedded Document Title',
  author: 'Embedded Author',
  creator: 'Creator Application',
  producer: 'Producer Application',
  creation_date: 'Creation Date',
  modification_date: 'Modification Date',
  page_count: 'Page Count',
  color_mode: 'Color Mode',
  sha256: 'SHA-256 Fingerprint',
}

const months = [
  'January', 'February', 'March',
  'April', 'May', 'June',
  'July', 'August', 'September',
  'October', 'November', 'December'
]

export function formatLabel(value) {
  if (value == null || value === '') return 'Not Assessed'

  const raw = String(value)
  const key = raw.trim().toLowerCase().replace(/\s+/g, '_')

  return labels[key] || raw
    .replace(/_/g, ' ')
    .replace(/\b\w/g, char => char.toUpperCase())
}

export function formatMetadataLabel(key) {
  return metadataLabels[String(key).toLowerCase()]
    || formatLabel(key)
}

export function formatNumber(value) {
  if (value == null || value === '') return 'Not Available'

  return typeof value === 'number'
    ? new Intl.NumberFormat('en-US', {
        maximumFractionDigits: 20
      }).format(value)
    : String(value)
}

export function formatBytes(bytes) {
  if (!Number.isFinite(bytes) || bytes < 0) {
    return 'Not Available'
  }

  const units = ['B', 'KiB', 'MiB', 'GiB', 'TiB']

  let value = bytes
  let index = 0

  while (value >= 1024 && index < units.length - 1) {
    value /= 1024
    index++
  }

  return `${value.toFixed(index === 0 ? 0 : 2)} ${units[index]}`
}

export function formatDate(value) {
  if (value == null || value === '') return 'Not Available'

  const raw = String(value)

  const pdf = raw.match(
    /^D:(\d{4})(\d{2})(\d{2})(\d{2})(\d{2})(\d{2})(Z|[+-]\d{2}'?\d{2}'?)?$/
  )

  const iso = raw.match(
    /^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2}):(\d{2})(?:\.\d+)?(Z|[+-]\d{2}:?\d{2})?$/
  )

  const match = pdf || iso

  if (!match) return raw

  const [, year, month, day, hour, minute, second, zone] = match

  const monthName = months[Number(month) - 1]

  if (!monthName) return raw

  const offset = zone?.replace(/'/g, '').replace(
    /^([+-]\d{2})(\d{2})$/, '$1:$2'
  )

  const timezone = !zone
    ? 'Timezone unspecified'
    : zone === 'Z' || offset === '+00:00'
      ? 'UTC'
      : `UTC${offset}`

  return `${day} ${monthName} ${year}, ${hour}:${minute}:${second} (${timezone})`
}

export function formatMetadataValue(value) {
  if (value == null || value === '') return 'Not Available'

  if (typeof value === 'number') return formatNumber(value)

  if (typeof value === 'object') return JSON.stringify(value)

  return formatDate(value)
}

export function formatScore(value) {
  return value == null ? 'Not Assessed' : formatNumber(value)
}