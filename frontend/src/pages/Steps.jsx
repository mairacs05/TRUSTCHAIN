import { useEffect, useMemo, useState } from 'react'
import { drawPhoto } from '../home/art.js'
import { Bytes, Seal, Traces } from '../home/faces.jsx'
import Pixels from '../home/Pixels.jsx'

function Photo() {
  const src = useMemo(() => drawPhoto(474, 316, true).toDataURL('image/jpeg', 0.86), [])
  return <img src={src} alt="" />
}

const Score = () => <b className="line-score">12</b>

const STEPS = [
  ['Check the file', 'Wrong types, damaged files and unsafe ZIPs are stopped first.', Photo],
  ['Make a fingerprint', 'SHA-256 turns the file into a code. Any change gives a new code.', Bytes],
  ['Read the signature', 'C2PA shows who signed the file and if it changed later.', () => <Seal broken />],
  ['Look for AI', 'AI models on this computer study the pixels or the writing.', () => <Pixels columns={24} rows={16} hot />],
  ['Find tool traces', 'Six rules search for names, settings and phrases from AI tools.', Traces],
  ['Give a verdict', 'The evidence becomes a score, with the reasons next to it.', Score],
]

// One file moves along a line and passes six gates. At each gate the plate
// shows what that step looks at.
export default function Steps() {
  const [at, setAt] = useState(0)
  const [shown, setShown] = useState(0)
  const [held, setHeld] = useState(false)
  useEffect(() => {
    if (held || matchMedia('(prefers-reduced-motion: reduce)').matches) return
    const timer = setTimeout(() => setAt((at + 1) % STEPS.length), at === STEPS.length - 1 ? 3200 : 2100)
    return () => clearTimeout(timer)
  }, [held, at])
  // The plate changes when it reaches the gate, not when it leaves the last one.
  useEffect(() => {
    const timer = setTimeout(() => setShown(at), at ? 620 : 0)
    return () => clearTimeout(timer)
  }, [at])
  const Face = STEPS[shown][2]

  return (
    <div className="line" style={{ '--at': at }} onPointerLeave={() => setHeld(false)}>
      <div className="line-stage" aria-hidden="true">
        <div className={`line-file ${at ? '' : 'start'}`}>
          <div className="scene">
            <div className="plate"><div className="plate-face" key={shown}><Face /></div></div>
          </div>
        </div>
        {STEPS.map(([name], i) => (
          <i key={name} className={`gate ${i === at ? 'on' : ''}`} style={{ '--i': i }} />
        ))}
      </div>
      <ol>
        {STEPS.map(([name, text], i) => (
          <li key={name} className={i === at ? 'on' : i < at ? 'past' : ''}
            onPointerEnter={() => { setHeld(true); setAt(i) }}>
            <h3>{name}</h3>
            <p>{text}</p>
          </li>
        ))}
      </ol>
    </div>
  )
}
