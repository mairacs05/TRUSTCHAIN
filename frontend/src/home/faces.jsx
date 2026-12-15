// Pictures that lie on the 3D plates.
import { useMemo } from 'react'
import { sealPath } from './art.js'

const CRACK = 'l-9 22 10 18-12 20 9 18-6 22'

export function Seal({ broken = false }) {
  const path = useMemo(() => sealPath(), [])
  if (!broken) return <svg className="seal" viewBox="0 0 100 100"><path d={path} /></svg>
  return (
    <svg className="seal broken" viewBox="0 0 100 100">
      <clipPath id="seal-left"><path d={`M0 0H54${CRACK}H0z`} /></clipPath>
      <clipPath id="seal-right"><path d={`M100 0H54${CRACK}H100z`} /></clipPath>
      <g transform="translate(-6 2) rotate(-6 50 50)"><path d={path} clipPath="url(#seal-left)" /></g>
      <g transform="translate(6 3) rotate(7 50 50)"><path d={path} clipPath="url(#seal-right)" /></g>
    </svg>
  )
}

const BYTES = '63a2e385466904d8841cbf2fd8ea6ac7cfdbbf17711eeca7'.match(/../g)

export function Bytes() {
  return <div className="bytes">{BYTES.map((byte, i) => <span key={i}>{byte}</span>)}</div>
}

export function Traces() {
  return (
    <pre className="traces">
      {'Camera    Pixel 9\nTaken     18:04\n'}
      <mark>Software  Midjourney</mark>
      {'\nSize      4080 x 3072\nAuthor    Student'}
    </pre>
  )
}
