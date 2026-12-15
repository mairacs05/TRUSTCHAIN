import { Check, Copy, FileText } from 'lucide-react'
import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { checksOf, downloadJson, downloadPdf, likelihood, toneOf, verdictName } from '../audit.js'
import { formatBytes, formatMetadataLabel, formatMetadataValue } from '../displayFormat.js'
import { Ring } from '../parts.jsx'
import { useResults } from '../results.jsx'

function Extra({ id, result }) {
  const { c2pa_result: c2pa, ai_result: ai, rule_flags: flags } = result
  if (id === 'signature' && c2pa.signer) {
    return (
      <dl>
        <dt>Signed by</dt><dd>{c2pa.signer}</dd>
        {c2pa.signed_with && <><dt>Made with</dt><dd>{c2pa.signed_with}</dd></>}
        {c2pa.source_type && <><dt>Origin</dt><dd>{c2pa.source_type}</dd></>}
      </dl>
    )
  }
  if (id === 'ai' && ai.models) {
    return (
      <div className="model-bars">
        {ai.models.map((model, i) => (
          <div key={model.name} title={model.name}>
            <span>Model {i + 1}</span>
            <div className="bar"><i style={{ width: likelihood(model.ai_likelihood) }} /></div>
            <b>{likelihood(model.ai_likelihood)}</b>
          </div>
        ))}
        <p>The three models are not equally reliable, so they are weighted before they are combined.</p>
      </div>
    )
  }
  if (id === 'ai' && ai.sections_checked) {
    return (
      <p>{ai.words_analysed.toLocaleString('en')} words in {ai.sections_checked === 1 ? 'one section' : `${ai.sections_checked} sections`}, {ai.sections_likely_ai} likely AI.</p>
    )
  }
  if (id === 'traces' && flags.length) {
    return (
      <dl>
        {flags.map(flag => [
          <dt key={flag.rule_id}>{flag.category}</dt>,
          <dd key={`${flag.rule_id}-found`}>{flag.matched_indicators.join(', ')}</dd>,
        ])}
      </dl>
    )
  }
  return null
}

export default function FileDetail() {
  const { id } = useParams()
  const { items, previews } = useResults()
  const [problem, setProblem] = useState('')
  const [copied, setCopied] = useState(false)
  const result = items.find(item => item.file_id === id)

  if (!result) {
    return (
      <div className="wrap page empty">
        <h1>This result is gone</h1>
        <p>Results are kept only while this browser tab is open.</p>
        <Link className="btn" to="/scan">Scan the file again</Link>
      </div>
    )
  }

  const tone = toneOf(result)
  const src = previews[id]
  const details = Object.entries(result.metadata).filter(([, value]) => value !== '' && value != null)

  async function copyHash() {
    try {
      await navigator.clipboard.writeText(result.sha256)
      setCopied(true)
      setTimeout(() => setCopied(false), 1800)
    } catch {
      setProblem('The browser did not allow copying. Select the code and copy it by hand.')
    }
  }

  return (
    <div className="wrap page">
      <Link className="back" to="/results">All results</Link>
      <div className="page-head">
        <h1 className="filename">{result.filename}</h1>
        <div className="row">
          <button type="button" className="btn small ghost" onClick={() => downloadJson([result])}>JSON</button>
          <button type="button" className="btn small"
            onClick={() => downloadPdf([result]).then(() => setProblem(''), e => setProblem(e.message))}>
            PDF report
          </button>
        </div>
      </div>
      {problem && <p className="problem" role="alert">{problem}</p>}

      <div className="detail">
        <section className={`panel verdict t-${tone}`}>
          <Ring score={result.score} tone={tone} />
          <div>
            <h2 className={`c-${tone}`}>{verdictName(result)}</h2>
            {result.explanations.slice(0, 3).map(text => <p key={text}>{text}</p>)}
            <p className="todo"><b>What to do</b>{result.recommendations.join(' ')}</p>
          </div>
        </section>

        <section className="panel preview">
          {src
            ? <img src={src} alt={`Preview of ${result.filename}`} />
            : <div><FileText size={54} strokeWidth={1.2} /><span>{(result.extension || '').slice(1).toUpperCase()}, {formatBytes(result.size_bytes)}</span></div>}
        </section>

        <section className="panel found">
          <h3>What we found</h3>
          {checksOf(result).map(check => (
            <article key={check.id}>
              <h4>{check.name}</h4>
              <div>
                <p>{check.detail}</p>
                <Extra id={check.id} result={result} />
              </div>
              <b className={`c-${check.tone}`}>{check.value}</b>
            </article>
          ))}
        </section>

        <div className="side">
          <section className="panel">
            <h3>How the score was made</h3>
            {result.score_breakdown.map(part => (
              <div key={part.id} className={`part ${part.value == null ? 'off' : ''}`}>
                <div><span>{part.name}</span><b>{part.value ?? 'No evidence'}</b></div>
                <div className="bar"><i style={{ width: `${part.value ?? 0}%` }} /></div>
                <span className="muted">{part.value == null ? 'Left out of the score' : `Weight ${part.weight * 100}%`}</span>
              </div>
            ))}
            <p className="muted note">
              A broken signature or hash limits the score to 20. Without proof of origin it cannot pass 70.
            </p>
          </section>
          <section className="panel">
            <h3>SHA-256 fingerprint</h3>
            <code className="hash">{result.sha256}</code>
            <button type="button" className="btn small ghost" onClick={copyHash}>
              {copied ? <Check size={16} /> : <Copy size={16} />}{copied ? 'Copied' : 'Copy'}
            </button>
          </section>
        </div>

        {details.length > 0 && (
          <section className="panel stored">
            <h3>Details stored in the file</h3>
            <dl>
              {details.map(([key, value]) => (
                <div key={key}><dt>{formatMetadataLabel(key)}</dt><dd>{formatMetadataValue(value)}</dd></div>
              ))}
            </dl>
            {result.warnings.map(text => <p key={text} className="muted note">{text}</p>)}
          </section>
        )}
      </div>
    </div>
  )
}
