import { useEffect, useMemo, useRef, useState } from 'react'
import { drawPhoto } from '../home/art.js'
import Pixels from '../home/Pixels.jsx'
import { Ring } from '../parts.jsx'

const CHECKS = [
  ['Digital signature', 'Who signed it, and did it change later?'],
  ['File fingerprint', 'Is it exactly the same file?'],
  ['AI content', 'Did AI make the picture?'],
  ['AI tool traces', 'Did an AI tool leave its name inside?'],
]

// Example values. The scores follow the same formula as the real scanner.
const PHOTOS = [
  {
    name: 'Original photo', moon: false, score: 98, tone: 'ok', verdict: 'Verified',
    results: [['Valid', 'ok'], ['Matches', 'ok'], ['6% AI', 'ok'], ['None', 'ok']],
  },
  {
    name: 'Moon added with AI', moon: true, score: 12, tone: 'bad', verdict: 'Suspicious',
    results: [['Broken', 'bad'], ['Changed', 'bad'], ['88% AI', 'bad'], ['Midjourney', 'warn']],
  },
]
const END = CHECKS.length + 1

function Run({ photo }) {
  const box = useRef(null)
  const [step, setStep] = useState(() =>
    (matchMedia('(prefers-reduced-motion: reduce)').matches ? END : -1))
  const picture = useMemo(
    () => drawPhoto(900, 760, photo.moon).toDataURL('image/jpeg', 0.86), [photo.moon])

  // Wait until the visitor can see it.
  useEffect(() => {
    const watch = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) return
      setStep(n => Math.max(n, 0))
      watch.disconnect()
    }, { threshold: 0.45 })
    watch.observe(box.current)
    return () => watch.disconnect()
  }, [])

  useEffect(() => {
    if (step < 0 || step >= END) return
    const timer = setTimeout(() => setStep(step + 1), 750)
    return () => clearTimeout(timer)
  }, [step])

  return (
    <>
      <div ref={box} className={`live-photo ${step >= 0 && step < END ? 'scanning' : ''}`}>
        <img src={picture} alt={photo.moon ? 'Mountains at sunset with a moon' : 'Mountains at sunset'} />
        {step >= 0 && step < END && <Pixels columns={26} rows={22} hot={photo.moon} />}
        <i className="live-beam" />
      </div>
      <div className="live-report">
        {CHECKS.map(([name, question], i) => {
          const [value, tone] = photo.results[i]
          const done = i < step
          return (
            <div key={name} className={done ? 'done' : ''}>
              <div><h3>{name}</h3><p>{question}</p></div>
              <b className={done ? `c-${tone}` : ''}>{done ? value : 'Checking'}</b>
            </div>
          )
        })}
        <div className={`live-verdict ${step >= END ? 'done' : ''}`} aria-live="polite">
          {step >= END && (
            <>
              <Ring score={photo.score} tone={photo.tone} size={84} />
              <h3 className={`c-${photo.tone}`}>{photo.verdict}</h3>
            </>
          )}
        </div>
      </div>
    </>
  )
}

export default function LiveScan() {
  const [choice, setChoice] = useState({ index: 1, run: 0 })
  return (
    <section className="section">
      <div className="section-head">
        <h2>Watch an example scan</h2>
        <div className="seg" role="group" aria-label="Example photo">
          {PHOTOS.map((photo, index) => (
            <button key={photo.name} type="button" aria-pressed={index === choice.index}
              className={index === choice.index ? 'on' : ''}
              onClick={() => setChoice(old => ({ index, run: old.run + 1 }))}>
              {photo.name}
            </button>
          ))}
        </div>
      </div>
      <div className="live"><Run key={choice.run} photo={PHOTOS[choice.index]} /></div>
    </section>
  )
}
