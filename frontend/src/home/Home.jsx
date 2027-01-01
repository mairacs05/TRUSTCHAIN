import { useEffect, useRef } from 'react'
import { Link } from 'react-router-dom'
import { ONLINE } from '../audit.js'
import { Reveal, Ring } from '../parts.jsx'
import Checks from './Checks.jsx'
import Dots from './Dots.jsx'

const ANSWERS = [
  ['Verified', 'ok', 92, 'A trusted signature or hash proves the file is unchanged.'],
  ['Needs review', 'warn', 61, 'Nothing is broken, but something is missing or unclear.'],
  ['Suspicious', 'bad', 20, 'The file was changed, or two checks point to hidden AI use.'],
  ['Not enough evidence', 'none', null, 'Too few checks could run, so we give no score.'],
]

function Layers() {
  const view = useRef(null)
  const labels = useRef(null)
  useEffect(() => {
    let stop
    let gone = false
    import('./layers.js').then(module => {
      if (gone) return
      try {
        stop = module.startLayers(view.current, labels.current)
      } catch {
        // No WebGL on this computer: the page works without the 3D scene.
      }
    })
    return () => {
      gone = true
      stop?.()
    }
  }, [])
  return (
    <div className="layers" aria-hidden="true">
      <canvas ref={view} />
      <div ref={labels} className="layer-labels" />
    </div>
  )
}

export default function Home() {
  return (
    <>
      <section className="hero">
        <Dots />
        <div className="wrap hero-grid">
          <div className="hero-text">
            <h1>See what a file is <span className="crimson-word">hiding.</span></h1>
            <p>
              TRUSTCHAIN takes a photo or document apart, layer by layer,
              and shows you the proof.
            </p>
            <div className="row">
              <Link className="btn" to="/scan">Scan a file</Link>
              <Link className="btn ghost" to="/how-it-works">How it works</Link>
            </div>
          </div>
          <Layers />
        </div>
      </section>

      <Checks />

      <section className="wrap section">
        <Reveal className="section-head">
          <h2>Four possible answers</h2>
          <p>Missing proof is never counted as a pass or a fail.</p>
        </Reveal>
        <Reveal className="answers">
          {ANSWERS.map(([name, tone, score, meaning]) => (
            <div key={name}>
              <Ring score={score} tone={tone} size={116} time={1600} />
              <h3 className={`c-${tone}`}>{name}</h3>
              <p>{meaning}</p>
            </div>
          ))}
        </Reveal>
      </section>

      <section className="wrap section">
        <Reveal className="closing">
          <div>
            <h2>{ONLINE ? 'Your files are not saved.' : 'Your files stay on your computer.'}</h2>
            <p>{ONLINE
              ? 'This online version checks a file on our server and does not store it. Do not upload private files.'
              : 'The AI models run here too. Nothing is sent to the internet.'}</p>
          </div>
          <Link className="btn" to="/scan">Scan a file</Link>
        </Reveal>
      </section>
    </>
  )
}
