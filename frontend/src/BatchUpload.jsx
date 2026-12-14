import { formatMetadataLabel, formatMetadataValue, formatDate, formatNumber, formatBytes, formatScore } from './displayFormat.js'
import { formatLabel } from './formatLabels'

import { useState } from 'react'
import {
  Files,
  FolderOpen,
  FileArchive,
  ShieldCheck,
  Download,
  X,
  LoaderCircle,
  AlertTriangle,
} from 'lucide-react'

const API = (
  import.meta.env.VITE_API_URL ||
  'http://127.0.0.1:8000'
).replace(/\/+$/, '')

const MB = 1024 * 1024

export default function BatchUpload({ mode = 'batch', preferences }) {
  const [files, setFiles] = useState([])
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [dragging, setDragging] = useState(false)

  const isZip = mode === 'zip'
  const isFolder = mode === 'folder'

  const UploadIcon = isZip
    ? FileArchive
    : isFolder
    ? FolderOpen
    : Files

  function selectFiles(items) {
    if (loading) return

    const selected = Array.from(items || [])

    setResult(null)
    setError('')

    if (isZip && selected.length !== 1) {
      setFiles([])
      setError('Please select one ZIP archive.')
      return
    }

    if (isZip || isFolder) {
      setFiles(selected)
      return
    }

    setFiles(previous => [
      ...previous,
      ...selected
    ])
  }

  function removeFile(index) {
    if (loading) return

    setFiles(previous =>
      previous.filter((_, i) => i !== index)
    )

    setResult(null)
    setError('')
  }

  async function runAudit() {
    if (!files.length || loading) return

    if (isZip) {
      if (
        files.length !== 1 ||
        !files[0].name.toLowerCase().endsWith('.zip')
      ) {
        setError('Please select one valid ZIP archive.')
        return
      }

      if (files[0].size > 250 * MB) {
        setError('ZIP exceeds the 250 MB limit.')
        return
      }
    } else {
      if (files.length > 200) {
        setError('Maximum 200 files per batch.')
        return
      }

      if (files.some(file => file.size > 100 * MB)) {
        setError('Each file must be 100 MB or smaller.')
        return
      }

      const totalSize = files.reduce(
        (sum, file) => sum + file.size,
        0
      )

      if (totalSize > 500 * MB) {
        setError('Batch exceeds the 500 MB limit.')
        return
      }
    }

    setLoading(true)
    setError('')
    setResult(null)

    try {
      const form = new FormData()
      form.append('preferences', JSON.stringify(preferences))

      if (isZip) {
        form.append('file', files[0])
      } else {
        files.forEach(file => {
          form.append('files', file)
        })
      }

      const endpoint = isZip ? 'zip' : 'batch'

      const response = await fetch(
        `${API}/api/audit/${endpoint}`,
        {
          method: 'POST',
          body: form,
        }
      )

      const data = await response.json().catch(() => null)

      if (!response.ok) {
        throw new Error(
          typeof data?.detail === 'string'
            ? data.detail
            : `Audit request failed: ${response.status}`
        )
      }

      if (!data || !data.summary) {
        throw new Error('Invalid response from security engine.')
      }

      setResult(data)
    } catch (err) {
      setError(
        err.message === 'Failed to fetch'
          ? 'Unable to connect to the TRUSTCHAIN security engine.'
          : err.message
      )
    } finally {
      setLoading(false)
    }
  }

  function exportJSON() {
    if (!result) return

    const blob = new Blob(
      [JSON.stringify(result, null, 2)],
      { type: 'application/json' }
    )

    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')

    link.href = url
    link.download =
      `TRUSTCHAIN-Batch-${result.batch_id}.json`

    document.body.appendChild(link)
    link.click()
    link.remove()

    setTimeout(() => URL.revokeObjectURL(url), 1000)
  }

  const totalSize = files.reduce(
    (sum, file) => sum + file.size,
    0
  )

  return (
    <>
      <div className="audit-panel">

        <div
          className={`upload-zone ${dragging ? 'dragging' : ''}`}
          onDragOver={event => {
            event.preventDefault()

            if (!loading && !isFolder) {
              setDragging(true)
            }
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={event => {
            event.preventDefault()
            setDragging(false)

            if (loading) return

            if (isFolder) {
              setError('Use Browse Folder to select a directory.')
              return
            }

            selectFiles(event.dataTransfer.files)
          }}
        >
          <UploadIcon size={48} />

          <h3>
            {isZip
              ? 'Upload ZIP archive'
              : isFolder
              ? 'Select a folder'
              : 'Upload multiple files'}
          </h3>

          <p>
            {isFolder
              ? 'Choose a directory from your device.'
              : 'Drag and drop or browse your device.'}
          </p>

          <label className="secondary-button">
            {isFolder ? 'Browse Folder' : 'Browse Files'}

            <input
              key={mode}
              type="file"
              hidden
              disabled={loading}
              multiple={!isZip}
              {...(
                isFolder
                  ? { webkitdirectory: '' }
                  : {}
              )}
              accept={
                isZip
                  ? '.zip'
                  : isFolder
                  ? undefined
                  : '.pdf,.docx,.png,.jpg,.jpeg,.txt'
              }
              onChange={event => {
                selectFiles(event.target.files)
                event.target.value = ''
              }}
            />
          </label>

          <small>
            {isZip
              ? 'ZIP ARCHIVE / MAXIMUM 250 MB'
              : 'PDF, DOCX, PNG, JPG, JPEG, TXT'}
          </small>

          <small>
            {!isZip &&
              'Maximum 200 files, 100 MB each, 500 MB total'}
          </small>
        </div>

        {!!files.length && (
          <div style={{
            marginTop: 20,
            marginBottom: 12,
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            flexWrap: 'wrap',
            gap: 12,
          }}>
            <div>
              <strong>
                {formatNumber(files.length)} file(s) selected
              </strong>

              <p>
                Total size: {formatBytes(totalSize)}
              </p>
            </div>

            <button
              type="button"
              className="secondary-button"
              disabled={loading}
              onClick={() => {
                setFiles([])
                setResult(null)
                setError('')
              }}
            >
              <X size={16} />
              Clear All
            </button>
          </div>
        )}

        <div style={{
          maxHeight: 320,
          overflowY: 'auto',
        }}>
          {files.map((file, index) => (
            <div
              className="selected-file"
              key={`${file.name}-${index}`}
            >
              <Files size={22} />

              <div style={{
                flex: 1,
                overflowWrap: 'anywhere',
              }}>
                <strong>
                  {file.webkitRelativePath || file.name}
                </strong>

                <p>
                  {formatBytes(file.size)}
                </p>
              </div>

              <button
                type="button"
                disabled={loading}
                aria-label={`Remove ${file.name}`}
                onClick={() => removeFile(index)}
              >
                <X size={20} />
              </button>
            </div>
          ))}
        </div>

        {error && (
          <div className="audit-error" role="alert">
            <AlertTriangle size={20} />
            {error}
          </div>
        )}

        <p style={{
          marginTop: 20,
          fontSize: 13,
          color: '#94a3b8',
        }}>
          Upload only files you are authorized to inspect.
          Selected files are submitted to the security engine
          for analysis.
        </p>

        <button
          type="button"
          className="primary-button audit-button"
          disabled={!files.length || loading}
          onClick={runAudit}
          style={{ marginTop: 20 }}
        >
          {loading ? (
            <>
              <LoaderCircle
                className="spinner"
                size={20}
              />
              Analyzing evidence...
            </>
          ) : (
            <>
              <ShieldCheck size={20} />
              Run Security Audit
            </>
          )}
        </button>
      </div>

      {result && (
        <div className="audit-results">

          <div className="results-header">
            <div>
              <div className="section-label">
                AUDIT EVIDENCE
              </div>

              <h3>Batch Analysis Report</h3>
            </div>

            <button
              type="button"
              className="secondary-button"
              onClick={exportJSON}
            >
              <Download size={18} />
              Export JSON
            </button>
          </div>

          <div className="evidence-card">
            <h3>
              <ShieldCheck size={22} />
              Assessment Overview
            </h3>

            <p>Scan status: {formatLabel(result.status)}</p>

            <p>Batch ID: {result.batch_id}</p>

            <p>
              Scan time: {formatDate(result.scan_timestamp)}
            </p>

            {result.ingestion_status && (
              <p>
                ZIP ingestion: {formatLabel(result.ingestion_status)}
              </p>
            )}
          </div>

          <div className="audit-summary-grid">
            {Object.entries(result.summary || {}).map(
              ([key, value]) => (
                <article
                  className="audit-stat"
                  key={key}
                >
                  <span>
                    {key.replaceAll('_', ' ').toUpperCase()}
                  </span>

                  <strong>{formatNumber(value)}</strong>
                </article>
              )
            )}
          </div>

          <div className="evidence-card">
            <h3>
              <Files size={22} />
              Individual File Evidence
            </h3>

            {(result.results || []).length === 0 && (
              <p>No file analysis results available.</p>
            )}

            {(result.results || []).map((item, index) => (
              <details
                key={item.file_id || index}
                style={{
                  padding: '16px 0',
                  borderBottom: '1px solid rgba(223, 37, 49, 0.18)',
                }}
              >
                <summary style={{
                  cursor: 'pointer',
                  overflowWrap: 'anywhere',
                  fontWeight: 600,
                }}>
                  {item.filename} - {formatLabel(item.scan_status)}
                </summary>

                <div className="batch-file-evidence" style={{ marginTop: 16 }}>

                  <p>Verdict: {formatLabel(item.verdict)}</p>

                  <p>
                    Trust score: {
                      formatScore(item.score)
                    }
                  </p>

                  <p>
                    Integrity: {
                      formatLabel(item.integrity_result?.status)
                    }
                  </p>

                  <p>
                    C2PA: {
                      formatLabel(item.c2pa_result?.status)
                    }
                  </p>

                  <p>
                    AI assessment: {
                      formatLabel(item.ai_result?.status)
                    }
                  </p>

                  <h4>SHA-256 Fingerprint</h4>

                  <code className="hash-value">
                    {item.sha256 || 'Hash unavailable'}
                  </code>

                  <h4>Extracted Metadata</h4>
<p className="metadata-disclaimer">
  Embedded metadata is extracted from the original file and may be outdated, modified, or inaccurate. It does not independently establish authenticity.
</p>

                  {Object.keys(item.metadata || {}).length
                    ? (
                      <div className="metadata-table">
                        {Object.entries(
                          item.metadata || {}
                        ).map(([key, value]) => (
                          <div
                            className="metadata-row"
                            key={key}
                          >
                            <span>
                              {formatMetadataLabel(key)}
                            </span>

                            <strong>
                              {formatMetadataValue(value)}
                            </strong>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p>No metadata available.</p>
                    )
                  }

                  <h4>Shadow-AI Policy Indicators</h4>

                  {item.rule_status !== 'success' ? (
                    <p>Policy assessment incomplete.</p>
                  ) : !(item.rule_flags || []).length ? (
                    <p>No matched policy indicators.</p>
                  ) : (
                    item.rule_flags.map((flag, i) => (
                      <div
                        className="policy-flag"
                        key={`${flag.rule_id}-${i}`}
                      >
                        <strong>
                          {flag.rule_id} - {formatLabel(flag.category)}
                        </strong>

                        <span className="severity-label">
                          {formatLabel(flag.severity)}
                        </span>

                        <p>{flag.reason}</p>

                        <small>
                          Indicators: {
                            flag.matched_indicators?.join(', ')
                            || 'None listed'
                          }
                        </small>
                      </div>
                    ))
                  )}

                  <small>
                    Policy indicators alone do not establish
                    AI-generated content.
                  </small>

                  <h4>Evidence Coverage</h4>

                  <p>
                    Available: {
                      item.evidence_coverage?.available?.map(formatLabel).join(', ')
                      || 'None'
                    }
                  </p>

                  <p>
                    Missing: {
                      item.evidence_coverage?.missing?.map(formatLabel).join(', ')
                      || 'None listed'
                    }
                  </p>

                  <h4>Security Recommendations</h4>

                  {[
                    ...(item.explanations || []),
                    ...(item.recommendations || []),
                    ...(item.warnings || []),
                  ].map((message, i) => (
                    <p key={i}>{message}</p>
                  ))}
                </div>
              </details>
            ))}
          </div>

          <div className="evidence-card">
            <h3>Duplicate Evidence</h3>

            {!(result.duplicates || []).length ? (
              <p>No identical file contents detected.</p>
            ) : (
              result.duplicates.map(group => (
                <div
                  key={group.sha256}
                  style={{ marginBottom: 20 }}
                >
                  <strong>
                    {formatNumber(group.count)} identical files detected
                  </strong>

                  <code className="hash-value">
                    {group.sha256}
                  </code>

                  {group.files.map((file, i) => (
                    <p key={file.file_id || i}>
                      {file.filename}
                    </p>
                  ))}
                </div>
              ))
            )}
          </div>

          <div className="evidence-card">
            <h3>
              <AlertTriangle size={22} />
              Rejected Files and Warnings
            </h3>

            {(result.rejected || []).map((item, i) => (
              <p key={`rejected-${i}`}>
                {item.filename}: {item.reason}
              </p>
            ))}

            {(result.results || [])
              .filter(item => item.scan_status === 'rejected')
              .map((item, i) => (
                <p key={`invalid-${i}`}>
                  {item.filename}: {
                    (item.warnings || []).join('; ') ||
                    'Validation rejected'
                  }
                </p>
              ))
            }

            {(result.warnings || []).map((warning, i) => (
              <p key={`warning-${i}`}>
                {warning}
              </p>
            ))}

            {!result.summary?.rejected_files &&
              !result.warnings?.length && (
                <p>No rejected files or batch warnings.</p>
              )
            }
          </div>

        </div>
      )}
    </>
  )
}
