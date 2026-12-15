import { useEffect, useState } from 'react'
import { Reveal } from '../parts.jsx'
import { Bytes, Seal, Traces } from './faces.jsx'
import Pixels from './Pixels.jsx'

const CHECKS = [
  ['Digital signature', 'Shows who signed the file, and if it changed later.', Seal],
  ['File fingerprint', 'A SHA-256 code. One small change makes a new code.', Bytes],
  ['AI content', 'AI models study the pixels, or the writing.', () => <Pixels columns={24} rows={16} hot />],
  ['AI tool traces', 'Finds names and settings that AI tools leave behind.', Traces],
]

// The layers of the file from the top of the page, placed side by side.
// A light beam scans them one after another, or the one under the mouse.
export default function Checks() {
  const [active, setActive] = useState(0)
  const [held, setHeld] = useState(false)
  useEffect(() => {
    if (held || matchMedia('(prefers-reduced-motion: reduce)').matches) return
    const timer = setInterval(() => setActive(n => (n + 1) % CHECKS.length), 2200)
    return () => clearInterval(timer)
  }, [held])

  return (
    <section className="wrap section">
      <Reveal className="section-head">
        <h2>Four checks on every file</h2>
        <p>Each one gives its own result.</p>
      </Reveal>
      <Reveal className="checks" style={{ '--at': active }} onPointerLeave={() => setHeld(false)}>
        {CHECKS.map(([name, text, Art], i) => (
          <article key={name} className={i === active ? 'on' : ''}
            onPointerEnter={() => { setHeld(true); setActive(i) }}>
            <div className="scene" aria-hidden="true">
              <div className="plate-base" />
              <div className="plate"><div className="plate-face"><Art /></div></div>
              <div className="plate-beam" />
            </div>
            <div className="check-text"><h3>{name}</h3><p>{text}</p></div>
          </article>
        ))}
      </Reveal>
    </section>
  )
}
