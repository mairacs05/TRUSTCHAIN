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
  error: 'Error'
}

export function formatLabel(value) {
  if (!value) return 'Not Assessed'

  return labels[value] || String(value)
    .replace(/_/g, ' ')
    .replace(/\b\w/g, char => char.toUpperCase())
}
