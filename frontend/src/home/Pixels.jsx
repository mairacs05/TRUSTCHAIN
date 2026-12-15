import { useMemo } from 'react'
import { random } from './art.js'

// A grid of pixels. With "hot", one patch is red: the models found something.
export default function Pixels({ columns, rows, hot }) {
  const cells = useMemo(() => {
    const next = random(5)
    return Array.from({ length: columns * rows }, () => next())
  }, [columns, rows])
  return (
    <div className="pixels" style={{ '--columns': columns }}>
      {cells.map((value, i) => {
        const distance = Math.hypot(
          (i % columns) - columns * 0.3, Math.floor(i / columns) - rows * 0.3)
        return (
          <i key={i} className={hot && distance < rows * 0.27 ? 'hot' : ''}
            style={{ '--v': value }} />
        )
      })}
    </div>
  )
}
