import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

import {
  formatLabel,
  formatDate,
  formatMetadataValue,
  formatMetadataLabel,
  formatNumber,
  formatBytes,
  formatScore
} from '../src/displayFormat.js'

test('PDF date formatting', () => {
  assert.equal(
    formatDate("D:20260908010142+05'00'"),
    '08 September 2026, 01:01:42 (UTC+05:00)'
  )
})

test('ISO timestamp formatting', () => {
  assert.equal(
    formatDate('2026-12-14T18:56:41.702527+00:00'),
    '14 December 2026, 18:56:41 (UTC)'
  )
})

test('Status consistency', () => {
  assert.equal(formatLabel('not_assessed'), 'Not Assessed')
  assert.equal(formatLabel('partial'), 'Partial')
  assert.equal(formatLabel('success'), 'Successful')
})

test('Metadata labels', () => {
  assert.equal(formatMetadataLabel('page_count'), 'Page Count')
  assert.equal(formatMetadataLabel('pages_processed'), 'Pages Processed')
})

test('Missing values', () => {
  assert.equal(formatMetadataValue(null), 'Not Available')
  assert.equal(formatScore(null), 'Not Assessed')
})

test('Numeric formatting', () => {
  assert.equal(formatNumber(39406), '39,406')
  assert.equal(formatScore(0), '0')
})

test('File size formatting', () => {
  assert.equal(formatBytes(1024), '1.00 KiB')
  assert.equal(formatBytes(1048576), '1.00 MiB')
})

test('Genuine Unicode is preserved', () => {
  const original = 'Microsoft\u00AE PowerPoint\u00AE 2019'
  assert.equal(formatMetadataValue(original), original)
})

test('Original hash is preserved', () => {
  const hash = 'abcdef0123456789'.repeat(4)
  assert.equal(formatMetadataValue(hash), hash)
})

for (const component of [
  'AuditWorkspace.jsx',
  'BatchUpload.jsx'
]) {
  test(`${component} uses shared metadata formatter`, () => {
    const source = readFileSync(
      new URL(`../src/${component}`, import.meta.url),
      'utf8'
    )

    assert.ok(source.includes('{formatMetadataValue(value)}'))
    assert.ok(!source.includes('formatLabel(formatLabel('))
    assert.ok(!/[\u00C3\u00C2\u00E2\uFFFD]/.test(source))
  })
}