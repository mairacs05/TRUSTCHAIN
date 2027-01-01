import { Check, Loader, TriangleAlert, X, FileText, Files, FileArchive, FolderOpen } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ONLINE, scanFile, scanZip, scanBatch } from '../audit.js'
import { formatBytes } from '../displayFormat.js'
import { useResults } from '../results.jsx'

import ScanSettings, { loadPreferences, savePreferences } from '../ScanSettings.jsx'

const MAX_FILE = ONLINE ? '4.5 MB' : '100 MB'
const MAX_TOTAL = ONLINE ? '4.5 MB in total' : '100 MB each'
const MAX_ZIP = ONLINE ? '4.5 MB' : '250 MB'

const MODES = {
  single: { name: 'Single file', icon: FileText, title: 'Drop one file here', button: 'Choose a file', hint: `Audit one document or image, up to ${MAX_FILE}` },
  files: { name: 'Multiple files', icon: Files, title: 'Drop files here', button: 'Choose files', hint: `PNG, JPG, PDF, DOCX, PPTX or TXT, up to ${MAX_TOTAL}` },
  zip: { name: 'ZIP archive', icon: FileArchive, title: 'Drop a ZIP here', button: 'Choose a ZIP', hint: `Up to ${MAX_ZIP} and 200 files` },
  folder: { name: 'Folder', icon: FolderOpen, title: 'Pick a folder to scan', button: 'Choose a folder', hint: 'Every PNG, JPG, PDF, DOCX, PPTX and TXT inside it' },
}

const STEPS = ['Checking the file type', 'Making the fingerprint', 'Reading the signature', 'Looking for AI content']

function Scanning() {
  const [step, setStep] = useState(0)
  useEffect(() => {
    const timer = setInterval(() => setStep(n => Math.min(n + 1, STEPS.length - 1)), 420)
    return () => clearInterval(timer)
  }, [])
  return STEPS[step]
}

function QueueItem({ item }) {
  const [src, setSrc] = useState(null)
  useEffect(() => {
    if (!item.file.type.startsWith('image/')) return
    const url = URL.createObjectURL(item.file)
    setSrc(url)
    return () => URL.revokeObjectURL(url)
  }, [item.file])
  const note = {
    waiting: 'Waiting', done: item.note, partial: item.note, error: item.note,
    scanning: <Scanning />,
  }[item.state]
  return (
    <li className={`queue-item s-${item.state}`}>
      <span className="thumb" style={src ? { backgroundImage: `url(${src})` } : undefined}>
        {!src && item.file.name.split('.').pop().slice(0, 4).toUpperCase()}
      </span>
      <div>
        <b title={item.file.name}>{item.file.name}</b>
        <span>{note}</span>
      </div>
      <span className="size">{formatBytes(item.file.size)}</span>
      {item.state === 'done' && <Check size={20} aria-label="Done" />}
      {item.state === 'partial' && <TriangleAlert size={20} aria-label="Some files were blocked" />}
      {item.state === 'error' && <X size={20} aria-label="Failed" />}
      {item.state === 'scanning' && <Loader size={20} className="spin" aria-label="Scanning" />}
    </li>
  )
}

export default function Scan() {
  const [mode, setMode] = useState('single')
  const [queue, setQueue] = useState([])

  const [busy, setBusy] = useState(false)
  const [over, setOver] = useState(false)
  const [hash, setHash] = useState('')
  const [preferences, setPreferences] = useState(loadPreferences)
  useEffect(() => savePreferences(preferences), [preferences])
  const [problem, setProblem] = useState('')
  const input = useRef(null)
  const { add, addBatch } = useResults()
  const navigate = useNavigate()
  const current = MODES[mode]
  const badHash = hash.trim() !== '' && !/^[0-9a-f]{64}$/i.test(hash.trim())

  // React does not know this attribute, so it is set by hand.
  useEffect(() => {
    input.current.webkitdirectory = mode === 'folder'
  }, [mode])

  async function start(list) {
    let files = [...list]
    setProblem('')
    if (busy || !files.length) return
    if (mode === 'single' && files.length !== 1) return setProblem('Choose exactly one file.')

    if (mode === 'zip' && !/\.zip$/i.test(files[0].name)) {
      return setProblem('Please choose a ZIP file.')
    }
    if (badHash) return setProblem('A SHA-256 code has 64 letters and numbers. Fix it or clear the box.')
    if (hash.trim() && (mode !== 'single' || files.length > 1)) {
      return setProblem('A trusted hash works for one file only. Choose one file or clear the box.')
    }
    if (mode === 'zip') files = files.slice(0, 1)


    setBusy(true)
    setQueue(files.map(file => ({ file, state: 'waiting' })))
    const update = (i, change) => setQueue(old =>
      old.map((item, j) => (j === i ? { ...item, ...change } : item)))
    // Use the selected scan preferences for every request.
    const finished = []
    let failed = false

    if (mode === 'files' || mode === 'folder') {
      setQueue(files.map(file => ({ file, state: 'scanning' })))

      try {
        const batch = await scanBatch(files, preferences)
        addBatch(batch)

        const accepted = batch.results.filter(
          result => result.scan_status !== 'rejected'
        )

        add(accepted)
        navigate('/results')

        setQueue(files.map(file => ({
          file,
          state: batch.status === 'success' ? 'done' : batch.status === 'rejected' ? 'error' : 'partial',
          note: 'Batch processed - see results',
        })))
      } catch (error) {
        setProblem(error.message)
        setQueue(files.map(file => ({
          file,
          state: 'error',
          note: error.message,
        })))
      } finally {
        setBusy(false)
      }

      return
    }

    for (const [i, file] of files.entries()) {
      update(i, { state: 'scanning' })
      try {
        if (mode === 'zip') {
          const batch = await scanZip(file, preferences)
          addBatch(batch)
          navigate('/results')
          const skipped = batch.summary.rejected_files
          add(batch.results.filter(r => r.scan_status !== 'rejected'))
          finished.push(...batch.results.filter(r => r.scan_status !== 'rejected'))
          if (!batch.summary.accepted_files) {
            throw new Error(batch.warnings[0] || batch.rejected[0]?.reason || 'No files could be read.')
          }
          update(i, {
            state: skipped ? 'partial' : 'done',
            note: `${batch.results.length} files scanned`
              + (skipped ? `, ${skipped} blocked: ${[...new Set(batch.rejected.map(file => file.reason))].join(' ')}` : ''),
          })
          failed ||= skipped > 0
        } else {
          const result = await scanFile(file, preferences, hash.trim())
          if (result.scan_status === 'rejected') throw new Error(result.warnings[0])
          add([result], file)
          finished.push(result)
          update(i, { state: result.scan_status === 'partial' ? 'partial' : 'done', note: result.verdict })
        }
      } catch (error) {
        failed = true
        update(i, { state: 'error', note: error.message })
      }
    }
    setBusy(false)
    // Go straight to the result, unless there is a problem to read first.
    if (finished.length && !failed && mode === 'single') {
      setTimeout(() => navigate(
        finished.length === 1 ? `/results/${finished[0].file_id}` : '/results'), 700)
    }
  }

  const done = queue.filter(item => !['waiting', 'scanning'].includes(item.state)).length

  return (
    <div className="wrap page">
      <div className="page-head">
        <h1>Scan files</h1>
        <div className="seg" role="group" aria-label="What to scan">
          {Object.entries(MODES).map(([key, value]) => (
            <button key={key} type="button" aria-pressed={key === mode} disabled={busy}
              className={key === mode ? 'on' : ''}
              onClick={() => { setMode(key); setProblem(''); setQueue([]); setHash('');  }}>
              <value.icon size={22} aria-hidden='true' />
              {value.name}
            </button>
          ))}
        </div>
      </div>

      <div className="scan-grid">
        <div className="scan-left">
        <div className={`drop ${over ? 'over' : ''} ${busy ? 'busy' : ''}`}
          onDragOver={event => { event.preventDefault(); setOver(mode !== 'folder') }}
          onDragLeave={() => setOver(false)}
          onDrop={event => {
            event.preventDefault()
            setOver(false)
            if (mode !== 'folder') start(event.dataTransfer.files)
          }}>
          <div className="beam" />
          <div className="sheets" aria-hidden="true"><i /><i /><i /><i /></div>
          <h2>{busy ? `Scanning ${Math.min(done + 1, queue.length)} of ${queue.length}` : current.title}</h2>
          <p>{current.hint}</p>
          <button type="button" className="btn" disabled={busy} onClick={() => input.current.click()}>
            {current.button}
          </button>
          <input ref={input} type="file" hidden aria-label={current.button}
            multiple={mode === 'files' || mode === 'folder'}
            accept={mode === 'zip' ? '.zip' : mode !== 'folder' ? preferences.formats.join(',') : undefined}
            onChange={event => { start(event.target.files); event.target.value = '' }} />
          {problem && <p className="problem" role="alert">{problem}</p>}
        </div>
          <ScanSettings
            section="formats"
            value={preferences}
            onChange={setPreferences}
            disabled={busy}
          />
        </div>

        <div className="side">

          {queue.length > 0 && (
            <section className="panel" aria-live="polite">
              <div className="panel-head">
                <h3>{busy ? 'Scanning' : 'Finished'}</h3>
                <span className="muted">{done} of {queue.length}</span>
              </div>
              <div className="bar"><i style={{ width: `${(done / queue.length) * 100}%` }} /></div>
              <ul className="queue">
                {queue.map((item, i) => <QueueItem key={i} item={item} />)}
              </ul>
              {!busy && queue.some(item => item.state === 'done' || item.state === 'partial') && (
                <button type="button" className="btn small" onClick={() => navigate('/results')}>See results</button>
              )}
            </section>
          )}
          <section className="panel">
            <h3><label htmlFor="hash">Compare with a trusted hash</label></h3>
            <p className="muted">Did the sender give you a SHA-256 code? Paste it to check that the file did not change.</p>
            <input id="hash" className="mono" value={hash} disabled={busy || mode !== "single"} spellCheck="false"
              aria-invalid={badHash} placeholder="Optional, for one file"
              onChange={event => setHash(event.target.value)} />
            {badHash && <p className="c-warn note">{hash.trim().length} of 64 letters and numbers</p>}
          </section>
          <ScanSettings value={preferences} onChange={setPreferences} disabled={busy} />
        </div>
      </div>
    </div>
  )
}
