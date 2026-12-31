import { useEffect, useRef, useState } from 'react'

const LENGTH = 2 * Math.PI * 44

// The score counts up from zero when the ring scrolls into view.
export function Ring({ score, tone, size = 168, time = 900 }) {
  const ref = useRef(null)
  const [shown, setShown] = useState(0)
  useEffect(() => {
    let frame
    const count = () => {
      const start = performance.now()
      const still = matchMedia('(prefers-reduced-motion: reduce)').matches
      const step = now => {
        const t = still ? 1 : Math.min(1, Math.max(0, now - start) / time)
        setShown(Math.round((score ?? 0) * (1 - (1 - t) ** 3)))
        if (t < 1) frame = requestAnimationFrame(step)
      }
      frame = requestAnimationFrame(step)
    }
    const observer = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) return
      observer.disconnect()
      count()
    }, { threshold: 0.8 })
    observer.observe(ref.current)
    return () => {
      observer.disconnect()
      cancelAnimationFrame(frame)
    }
  }, [score, time])
  return (
    <div ref={ref} className={`ring t-${tone}`} style={{ '--size': `${size}px` }}>
      <svg viewBox="0 0 100 100" aria-hidden="true">
        <circle cx="50" cy="50" r="44" />
        {shown > 0 && (
          <circle className="v" cx="50" cy="50" r="44"
            strokeDasharray={`${(LENGTH * shown) / 100} ${LENGTH}`} />
        )}
      </svg>
      <div>
        <b>{score == null ? '–' : shown}</b>
        <span>{score == null ? 'no score' : 'out of 100'}</span>
      </div>
    </div>
  )
}

export function Thumb({ result, src }) {
  if (src) return <span className="thumb" style={{ backgroundImage: `url(${src})` }} />
  return <span className="thumb">{(result.extension || '').slice(1).toUpperCase() || '?'}</span>
}

// Adds the class "in" once the element scrolls into view.
export function Reveal({ as: Tag = 'div', className = '', children, ...rest }) {
  const ref = useRef(null)
  useEffect(() => {
    const observer = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) return
      entry.target.classList.add('in')
      observer.disconnect()
    }, { threshold: 0.12 })
    observer.observe(ref.current)
    return () => observer.disconnect()
  }, [])
  return <Tag ref={ref} className={`reveal ${className}`} {...rest}>{children}</Tag>
}
