export function formatMetadataLabel(key) {
  const labels = {
    title: 'Embedded Document Title',
    author: 'Embedded Author',
    creator: 'Creator Application',
    producer: 'Producer Application',
    creation_date: 'Creation Date',
    modification_date: 'Modification Date',
    page_count: 'Page Count',
    color_mode: 'Color Mode'
  }

  return labels[key.toLowerCase()] ||
    key.replaceAll('_', ' ')
}

export function formatMetadataValue(value) {
  if (value === null || value === undefined) {
    return 'Unavailable'
  }

  if (typeof value === 'object') {
    return JSON.stringify(value)
  }

  const raw = String(value)

  const match = raw.match(
    /^D:(\d{4})(\d{2})(\d{2})(\d{2})(\d{2})(\d{2})(Z|[+-]\d{2}'?\d{2}'?)?$/
  )

  if (!match) return raw

  const [, year, month, day, hour, minute, second, zone] = match

  const months = [
    'January', 'February', 'March',
    'April', 'May', 'June',
    'July', 'August', 'September',
    'October', 'November', 'December'
  ]

  const monthName = months[Number(month) - 1]

  if (!monthName) return raw

  const timezone = zone === 'Z'
    ? ' (UTC)'
    : zone
      ? ` (UTC${zone.replace(/'/g, '').replace(/^([+-]\d{2})(\d{2})$/, '$1:$2')})`
      : ' (Timezone unspecified)'

  return `${day} ${monthName} ${year}, ${hour}:${minute}:${second}${timezone}`
}