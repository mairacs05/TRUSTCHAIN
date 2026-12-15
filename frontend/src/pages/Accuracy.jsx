import { useEffect, useState } from 'react'
import { percent } from '../audit.js'
import { Reveal } from '../parts.jsx'

const COLUMNS = 15
// Wrong answers are spread over the plate. Their place has no meaning.
const PLACES = [38, 97, 21, 68, 112, 9, 79, 54, 30, 103]

function TilePlate({ total, mistakes }) {
  const wrong = new Set(PLACES.slice(0, mistakes))
  return (
    <div className="tile-scene" aria-hidden="true">
      <div className="tile-plate">
        {Array.from({ length: total }, (_, i) => (
          <i key={i} className={wrong.has(i) ? 'wrong' : ''}
            style={{ '--d': `${((i % COLUMNS) + Math.floor(i / COLUMNS)) * 45}ms` }} />
        ))}
      </div>
    </div>
  )
}

// Shows the numbers measured by scripts/evaluate_models.py.
export default function Accuracy() {
  const [data, setData] = useState(null)
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    fetch('/api/evaluation')
      .then(reply => (reply.ok ? reply.json() : Promise.reject()))
      .then(setData, () => setFailed(true))
  }, [])
  if (failed) return <p className="muted">The test results could not be loaded. Check that the Python server is running.</p>
  if (!data) return <p className="muted">Loading test results</p>
  return (
    <div className="accuracy">
      {[['Photos and pictures', data.image], ['English text', data.text]].map(([name, kind]) => {
        const correct = kind.true_positive + kind.true_negative
        const mistakes = kind.samples - correct
        return (
          <Reveal key={name}>
            <TilePlate total={kind.samples} mistakes={mistakes} />
            <div className="accuracy-line">
              <b>{percent(kind.accuracy)}</b>
              <div>
                <h3>{name}</h3>
                <p>{correct} of {kind.samples} files correct, {mistakes} wrong</p>
              </div>
            </div>
            <dl>
              <div><dt>Precision</dt><dd>{percent(kind.precision)}</dd></div>
              <div><dt>Recall</dt><dd>{percent(kind.recall)}</dd></div>
              <div><dt>F1 score</dt><dd>{percent(kind.f1)}</dd></div>
              <div><dt>Time per file</dt><dd>{(kind.average_ms / 1000).toFixed(1)} s</dd></div>
            </dl>
          </Reveal>
        )
      })}
    </div>
  )
}
