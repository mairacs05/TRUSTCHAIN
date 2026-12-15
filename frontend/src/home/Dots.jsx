import { useEffect, useRef } from 'react'
import { random } from './art.js'

const COUNT = 360

// Small blue dots that float slowly around the 3D file, like dust.
export default function Dots() {
  const ref = useRef(null)

  useEffect(() => {
    const element = ref.current
    const ctx = element.getContext('2d')
    const calm = matchMedia('(prefers-reduced-motion: reduce)').matches
    const next = random(3)
    const spread = () => (next() - 0.5) * 11
    const dots = Array.from({ length: COUNT }, () => [spread(), spread(), spread()])
    const mouse = { y: 0, toY: 0 }
    let width = 0
    let height = 0
    let frame = 0

    function draw(now) {
      mouse.y += (mouse.toY - mouse.y) * 0.05
      ctx.clearRect(0, 0, width, height)
      ctx.fillStyle = '#d83c50'
      const turn = (now / 1000) * 0.02
      const sin = Math.sin(turn)
      const cos = Math.cos(turn)
      // The camera looks down at the middle from a small height.
      const tilt = Math.atan2(4.2 - mouse.y * 0.8, 9.4)
      for (const [x, y, z] of dots) {
        const depth = z * cos - x * sin
        const away = 10.3 - depth * Math.cos(tilt) - y * Math.sin(tilt)
        if (away < 1) continue
        const scale = (height * 1.74) / away
        const size = Math.min(3, 18 / away)
        ctx.globalAlpha = Math.min(0.8, 6.5 / away)
        ctx.fillRect(
          width / 2 + (x * cos + z * sin) * scale,
          height / 2 - (y * Math.cos(tilt) - depth * Math.sin(tilt)) * scale,
          size, size)
      }
      if (!calm) frame = requestAnimationFrame(draw)
    }

    const resize = new ResizeObserver(() => {
      const ratio = Math.min(devicePixelRatio, 2)
      width = element.clientWidth
      height = element.clientHeight
      element.width = width * ratio
      element.height = height * ratio
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0)
      if (calm) draw(0)
    })
    resize.observe(element)
    // Pause when the hero is scrolled away, to save battery.
    const watch = new IntersectionObserver(([entry]) => {
      cancelAnimationFrame(frame)
      if (entry.isIntersecting && !calm) frame = requestAnimationFrame(draw)
    })
    watch.observe(element)
    const move = event => { mouse.toY = (event.clientY / innerHeight) * 2 - 1 }
    addEventListener('pointermove', move)

    return () => {
      cancelAnimationFrame(frame)
      resize.disconnect()
      watch.disconnect()
      removeEventListener('pointermove', move)
    }
  }, [])

  return <canvas ref={ref} className="dots-field" aria-hidden="true" />
}
