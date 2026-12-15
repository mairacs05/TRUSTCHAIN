import BatchSummary from '../BatchSummary.jsx'
import { useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { AI_LABELS, checksOf, downloadJson, downloadPdf, toneOf, verdictName } from '../audit.js'
import { Thumb } from '../parts.jsx'
import { useResults } from '../results.jsx'

const GROUPS = [
  ['ok', 'Verified'], ['warn', 'Needs review'],
  ['bad', 'Suspicious'], ['none', 'Not enough evidence'],
]

export default function Dashboard() {
  const { items, previews, batches, clear } = useResults()
  const [filter, setFilter] = useState(null)
  const [problem, setProblem] = useState('')
  const navigate = useNavigate()

  const { counts, copies, scored } = useMemo(() => {
    const tally = {}
    const hashes = {}
    for (const item of items) {
      const tone = toneOf(item)
      tally[tone] = (tally[tone] || 0) + 1
      if (item.sha256) hashes[item.sha256] = (hashes[item.sha256] || 0) + 1
    }
    return {
      counts: tally,
      copies: Object.values(hashes).reduce((sum, n) => sum + n - 1, 0),
      scored: items.filter(item => item.score != null),
    }
  }, [items])

  if (!items.length && !batches.length) {
    return (
      <div className="wrap page empty">
        <div className="sheets" aria-hidden="true"><i /><i /><i /><i /></div>
        <h1>No results yet</h1>
        <p>Scan a photo or document and the results will show up here.</p>
        <Link className="btn" to="/scan">Scan a file</Link>
      </div>
    )
  }

  const shown = filter ? items.filter(item => toneOf(item) === filter) : items
  const average = scored.length
    ? Math.round(scored.reduce((sum, item) => sum + item.score, 0) / scored.length) : null

  return (
    <div className="wrap page">
      <div className="page-head">
        <h1>Results</h1>
        <div className="row">
          <button type="button" className="btn small ghost" onClick={clear}>Clear results</button>
          <button type="button" className="btn small ghost" onClick={() => downloadJson(items)}>JSON</button>
          <button type="button" className="btn small"
            onClick={() => downloadPdf(items).then(() => setProblem(''), e => setProblem(e.message))}>
            PDF report
          </button>
        </div>
      </div>
      {problem && <p className="problem" role="alert">{problem}</p>}

      {batches.map(batch => (
        <details key={batch.batch_id} className="panel" style={{ marginBottom: 16 }}>
          <summary style={{ cursor: 'pointer' }}>
            Batch audit - {batch.summary.total_files} files - {batch.status}
          </summary>
          <BatchSummary batch={batch} />
        </details>
      ))}

      <div className="dash">
        <section className="panel totals">
          <div className="figures">
            <div><b>{items.length}</b><span>{items.length === 1 ? 'file scanned' : 'files scanned'}</span></div>
            <div><b>{average ?? '–'}</b><span>average score</span></div>
            <div><b>{copies}</b><span>{copies === 1 ? 'exact copy' : 'exact copies'}</span></div>
          </div>
          <div className="stack" aria-hidden="true">
            {GROUPS.filter(([tone]) => counts[tone]).map(([tone]) => (
              <i key={tone} className={`b-${tone}`} style={{ flexGrow: counts[tone] }} />
            ))}
          </div>
          <div className="legend" role="group" aria-label="Filter by verdict">
            {GROUPS.map(([tone, name]) => (
              <button key={tone} type="button" aria-pressed={filter === tone} disabled={!counts[tone]}
                className={filter === tone ? 'on' : ''}
                onClick={() => setFilter(filter === tone ? null : tone)}>
                <i className={`b-${tone}`} />{name}<b>{counts[tone] || 0}</b>
              </button>
            ))}
          </div>
        </section>

        <section className="panel map">
          <h3>Trust map</h3>
          <div className="map-scroll">
            <table>
              <thead>
                <tr>
                  <th scope="col">File</th>
                  {['Signature', 'Hash', 'AI content', 'AI traces'].map(name => <th key={name} scope="col">{name}</th>)}
                </tr>
              </thead>
              <tbody>
                {shown.slice(0, 60).map(item => (
                  <tr key={item.file_id}>
                    <th scope="row" title={item.filename}>{item.filename}</th>
                    {checksOf(item).map(check => (
                      <td key={check.id} className={`m-${check.tone}`} title={check.detail}>{check.value}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="panel files">
          <table>
            <thead>
              <tr><th scope="col">File</th><th scope="col">Verdict</th><th scope="col" className="wide-only">AI content</th><th scope="col">Score</th></tr>
            </thead>
            <tbody>
              {shown.map(item => (
                <tr key={item.file_id} onClick={() => navigate(`/results/${item.file_id}`)}>
                  <td>
                    <Thumb result={item} src={previews[item.file_id]} />
                    <Link to={`/results/${item.file_id}`} onClick={event => event.stopPropagation()}>{item.filename}</Link>
                  </td>
                  <td className={`c-${toneOf(item)}`}>{verdictName(item)}</td>
                  <td className="wide-only muted">{AI_LABELS[item.ai_origin]}</td>
                  <td className="score">{item.score ?? '–'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      </div>
    </div>
  )
}
