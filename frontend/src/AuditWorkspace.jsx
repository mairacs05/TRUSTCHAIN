import { formatMetadataLabel, formatMetadataValue, formatDate, formatNumber, formatBytes, formatScore } from './displayFormat.js'
import { formatLabel } from './formatLabels'
import BatchUpload from './BatchUpload'
import ScanSettings, { defaultPreferences } from './ScanSettings'
import { File, Files, FileArchive, FolderOpen } from 'lucide-react'
import { useState } from 'react'
import {
  UploadCloud,
  ShieldCheck,
  Fingerprint,
  FileSearch,
  AlertTriangle,
  LoaderCircle,
  Download,
  X,
} from 'lucide-react'

export default function AuditWorkspace() {
  const [mode, setMode] = useState('single')
  const [preferences, setPreferencesState] = useState(() => {
    try {
      const saved = sessionStorage.getItem('trustchain-preferences-v1')

      return saved
        ? { ...defaultPreferences, ...JSON.parse(saved) }
        : defaultPreferences
    } catch {
      return defaultPreferences
    }
  })

  function setPreferences(nextPreferences) {
    setPreferencesState(nextPreferences)

    try {
      sessionStorage.setItem(
        'trustchain-preferences-v1',
        JSON.stringify(nextPreferences)
      )
    } catch {
      // Continue normally if browser storage is unavailable.
    }
  }
  const [file, setFile] = useState(null)
  const [expectedHash, setExpectedHash] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [dragging, setDragging] = useState(false)

  function selectFile(selectedFile) {
    if (!selectedFile || loading) return

    if (selectedFile.size > 100 * 1024 * 1024) {
      setFile(null)
      setResult(null)
      setError('File exceeds the 100 MB limit.')
      return
    }

    if (selectedFile.size === 0) {
      setFile(null)
      setResult(null)
      setError('Empty files are not supported.')
      return
    }

    if (!/\.(pdf|docx|png|jpg|jpeg|txt)$/i.test(selectedFile.name)) {
      setFile(null)
      setResult(null)
      setError('Unsupported file format.')
      return
    }
    setFile(selectedFile)
    setResult(null)
    setError('')
  }

  async function runAudit() {
    if (!file || loading) return

    const reference = expectedHash.trim()

    if (reference && !/^[a-fA-F0-9]{64}$/.test(reference)) {
      setError('Enter a valid 64-character SHA-256 hash.')
      return
    }

    setLoading(true)
    setError('')
    setResult(null)

    try {
      const formData = new FormData()
      formData.append('file', file)
      formData.append('preferences', JSON.stringify(preferences))

      if (reference) {
        formData.append('expected_hash', reference)
      }

      const response = await fetch(
        `${import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'}/api/audit`,
        {
          method: 'POST',
          body: formData,
        }
      )

      if (!response.ok) {
        throw new Error(`Audit request failed: ${response.status}`)
      }

      const data = await response.json()
      setResult(data)
    } catch (err) {
      setError(
        err.message +
        '. Make sure the Python API is running and accessible.'
      )
    } finally {
      setLoading(false)
    }
  }

  function downloadReport() {
    if (!result) return

    const blob = new Blob(
      [JSON.stringify(result, null, 2)],
      { type: 'application/json' }
    )

    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')

    link.href = url
    link.download = `TRUSTCHAIN-${result.file_id}.json`
    link.click()

    URL.revokeObjectURL(url)
  }

  return (
    <section id="workspace" className="audit-workspace">

      <div className="section-label">
        03 / SECURITY WORKSPACE
      </div>

      <h2>
        Investigate with{' '}
        <span className="gradient-text">confidence.</span>
      </h2>

      <p className="section-description">
        Submit digital content for evidence-based security
        analysis using the TRUSTCHAIN security engine.
      </p>

      <ScanSettings
        value={preferences}
        onChange={setPreferences}
      />

      <div className="audit-mode-selector">
  {[
    { id: 'single', label: 'Single File', Icon: File },
    { id: 'batch', label: 'Multiple Files', Icon: Files },
    { id: 'zip', label: 'ZIP Archive', Icon: FileArchive },
    { id: 'folder', label: 'Select Folder', Icon: FolderOpen },
  ].map(({ id, label, Icon }) => (
    <button
      key={id}
      type="button"
      className={mode === id ? 'primary-button' : 'secondary-button'}
      aria-pressed={mode === id}
      disabled={loading}
      onClick={() => {
        setMode(id)
        setFile(null)
        setExpectedHash('')
        setResult(null)
        setError('')
      }}
    >
      <Icon size={20} />
      {label}
    </button>
  ))}
</div>

{mode === 'single' && (
<div className="audit-panel">

        <div
          className={`upload-zone ${dragging ? 'dragging' : ''}`}
          onDragOver={(event) => {
            event.preventDefault()
            if (!loading) setDragging(true)
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(event) => {
            event.preventDefault()
            setDragging(false)
            selectFile(event.dataTransfer.files[0])
          }}
        >
          <UploadCloud size={48} />

          <h3>Upload digital evidence</h3>

          <p>Drag and drop a file or browse your device.</p>

          <label className="secondary-button">
            Browse Files

            <input
              type="file"
              accept=".pdf,.docx,.png,.jpg,.jpeg,.txt"
              disabled={loading}
              hidden
              onChange={(event) => {
                selectFile(event.target.files[0])
                event.target.value = ''
              }}
            />
          </label>

          <small>PDF, DOCX, PNG, JPG, JPEG, TXT</small>
        </div>

        {file && (
          <div className="selected-file">
            <FileSearch size={24} />

            <div>
              <strong>{file.name}</strong>
              <p>{formatBytes(file.size)}</p>
            </div>

            <button
              type="button"
              disabled={loading}
              aria-label="Remove selected file"
              onClick={() => {
                setFile(null)
                setResult(null)
                setError('')
              }}
            >
              <X size={20} />
            </button>
          </div>
        )}

        <div className="reference-field">
          <label htmlFor="reference-hash">
            Trusted SHA-256 Reference (Optional)
          </label>

          <input
            id="reference-hash"
            type="text"
            placeholder="Enter a trusted reference hash"
            value={expectedHash}
            disabled={loading}
            onChange={(event) =>
              setExpectedHash(event.target.value)
            }
          />

          <small>
            Compare the uploaded file against a known
            SHA-256 fingerprint.
          </small>
        </div>

        {error && (
          <div className="audit-error" role="alert">
            <AlertTriangle size={20} />
            {error}
          </div>
        )}

        <button
          className="primary-button audit-button"
          onClick={runAudit}
          disabled={!file || loading}
        >
          {loading ? (
            <>
              <LoaderCircle className="spinner" size={20} />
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

      )}

{mode === 'single' && result && (
        <div className="audit-results">

          <div className="results-header">
            <div>
              <div className="section-label">
                AUDIT EVIDENCE
              </div>
              <h3>Security Analysis Report</h3>
            </div>

            <button
              className="secondary-button"
              onClick={downloadReport}
            >
              <Download size={18} />
              Export JSON
            </button>
          </div>

          <div className="audit-summary-grid">

            <article className="audit-stat">
              <span>SCAN STATUS</span>
              <strong>{formatLabel(result.scan_status)}</strong>
            </article>

            <article className="audit-stat">
              <span>POLICY FLAGS</span>
              <strong>
                {formatNumber(result.rule_flags?.length ?? 0)}
              </strong>
            </article>

            <article className="audit-stat">
              <span>INTEGRITY STATUS</span>
              <strong>
                {formatLabel(result.integrity_result?.status)}
              </strong>
            </article>

            <article className="audit-stat">
              <span>TRUST SCORE</span>
              <strong>
                {formatScore(result.score)}
              </strong>
            </article>

          </div>

          <div className="evidence-card">
            <h3>
              <ShieldCheck size={22} />
              Audit Verdict
            </h3>

            <p>{formatLabel(result.verdict)}</p>
          </div>

          <div className="evidence-card">
            <h3>
              <Fingerprint size={22} />
              SHA-256 Fingerprint
            </h3>

            <code className="hash-value">
              {result.sha256 ?? 'Unavailable'}
            </code>
          </div>

          <div className="evidence-card">
            <h3>
              <FileSearch size={22} />
              Extracted Metadata
            </h3>
<p className="metadata-disclaimer">
  Embedded metadata is extracted from the original file and may be outdated, modified, or inaccurate. It does not independently establish authenticity.
</p>

            {Object.keys(result.metadata ?? {}).length ? (
              <div className="metadata-table">
                {Object.entries(result.metadata).map(
                  ([key, value]) => (
                    <div className="metadata-row" key={key}>
                      <span>{formatMetadataLabel(key)}</span>
                      <strong>
                        {formatMetadataValue(value)}
                      </strong>
                    </div>
                  )
                )}
              </div>
            ) : (
              <p>No metadata available.</p>
            )}
          </div>

          <div className="evidence-card">
            <h3>
              <AlertTriangle size={22} />
              Shadow-AI Policy Assessment
            </h3>

            {result.rule_status !== 'success' ? (
              <p>Policy assessment incomplete.</p>
            ) : result.rule_flags?.length ? (
              result.rule_flags.map((flag, index) => (
                <div
                  className="policy-flag"
                  key={`${flag.rule_id}-${index}`}
                >
                  <strong>
                    {flag.rule_id} - {formatLabel(flag.category)}
                  </strong>

                  <span className="severity-label">
                    {formatLabel(flag.severity)}
                  </span>

                  <p>{flag.reason}</p>

                  <small>
                    Indicators:{' '}
                    {flag.matched_indicators?.join(', ')}
                  </small>
                </div>
              ))
            ) : (
              <p>No configured policy indicators detected.</p>
            )}

            <small>
              Policy indicators alone do not establish
              AI-generated content.
            </small>
          </div>

          <div className="evidence-card">
            <h3>Evidence Coverage</h3>

            <p>
              Available:{' '}
              {result.evidence_coverage?.available?.map(formatLabel).join(', ')
                || 'None'}
            </p>

            <p>
              Missing:{' '}
              {result.evidence_coverage?.missing?.map(formatLabel).join(', ')
                || 'None listed'}
            </p>

            <p>
              C2PA assessment:{' '}
              {formatLabel(result.c2pa_result?.status)}
            </p>

            <p>
              AI detection:{' '}
              {formatLabel(result.ai_result?.status)}
            </p>
          </div>

          {!!result.warnings?.length && (
            <div className="evidence-card">
              <h3>Security Warnings</h3>

              {result.warnings.map((warning, index) => (
                <p key={index}>{warning}</p>
              ))}
            </div>
          )}

          <div className="evidence-card">
            <h3>Security Recommendations</h3>

            {result.recommendations?.map((item, index) => (
              <p key={index}>{item}</p>
            ))}
          </div>

        </div>
      )}
    {mode !== 'single' && (
  <BatchUpload key={mode} mode={mode} preferences={preferences} />
)}
    </section>
  )
}
