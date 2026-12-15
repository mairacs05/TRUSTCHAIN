// Pictures are drawn in code, so the site needs no stock photos.

export function canvas(width, height) {
  const element = document.createElement('canvas')
  element.width = width
  element.height = height
  return [element, element.getContext('2d')]
}

export function random(seed) {
  let state = seed
  return () => {
    state = (Math.imul(state ^ (state >>> 15), 2246822519) + 0x9e3779b9) | 0
    return (state >>> 0) / 4294967296
  }
}

const RIDGES = [
  ['#6d5a80', 0.56, 70, 1.3], ['#463f68', 0.64, 95, 2.1],
  ['#28294e', 0.73, 80, 3.4], ['#121733', 0.84, 60, 5],
]

export function drawPhoto(width, height, withMoon) {
  const [element, ctx] = canvas(width, height)
  const next = random(7)
  const sky = ctx.createLinearGradient(0, 0, 0, height * 0.75)
  sky.addColorStop(0, '#16254a')
  sky.addColorStop(0.38, '#4a4a7c')
  sky.addColorStop(0.68, '#c9737a')
  sky.addColorStop(1, '#f7bf86')
  ctx.fillStyle = sky
  ctx.fillRect(0, 0, width, height)

  const sunX = width * 0.66
  const sunY = height * 0.56
  const sun = ctx.createRadialGradient(sunX, sunY, 4, sunX, sunY, width * 0.3)
  sun.addColorStop(0, '#fff0c9')
  sun.addColorStop(0.1, '#ffe0a0cc')
  sun.addColorStop(1, '#ffb07000')
  ctx.fillStyle = sun
  ctx.fillRect(0, 0, width, height)

  RIDGES.forEach(([colour, level, rise, waves], i) => {
    ctx.fillStyle = colour
    ctx.beginPath()
    ctx.moveTo(0, height)
    for (let x = 0; x <= width; x += 3) {
      const t = (x / width) * 6.28 * waves + i * 2.1
      const bump = Math.abs(Math.sin(t * 0.5)) * 0.8 + Math.sin(t * 1.7) * 0.22
        + Math.sin(t * 5.1) * 0.07 + Math.sin(t * 17) * 0.015
      ctx.lineTo(x, height * level - (rise * bump * height) / 800)
    }
    ctx.lineTo(width, height)
    ctx.fill()
  })

  for (let i = 0; i < 90; i++) {
    ctx.fillStyle = `rgba(255,${(190 + next() * 50) | 0},120,${0.4 + next() * 0.6})`
    const size = 1 + (next() * 2.2 * width) / 1200
    ctx.fillRect(width * (0.08 + next() * 0.5), height * (0.88 + next() * 0.08), size, size)
  }

  if (withMoon) {
    const dot = (x, y, r, colour) => {
      ctx.fillStyle = colour
      ctx.beginPath()
      ctx.arc(width * x, height * y, height * r, 0, 7)
      ctx.fill()
    }
    dot(0.3, 0.2, 0.075, '#fdf3d8')
    dot(0.29, 0.19, 0.013, '#e6d9b8')
    dot(0.312, 0.218, 0.02, '#e6d9b8')
    dot(0.293, 0.228, 0.009, '#e6d9b8')
  }

  const pixels = ctx.getImageData(0, 0, width, height)
  for (let i = 0; i < pixels.data.length; i += 4) {
    const grain = (next() - 0.5) * 13
    pixels.data[i] += grain
    pixels.data[i + 1] += grain
    pixels.data[i + 2] += grain
  }
  ctx.putImageData(pixels, 0, 0)
  return element
}

// Wavy rings like the ones printed on certificates.
export function sealPath(rings = 16, petals = 10) {
  let path = ''
  for (let k = 0; k < rings; k++) {
    for (let i = 0; i <= 120; i++) {
      const a = (i / 120) * Math.PI * 2
      const r = 22 + k * 1.35 + 5.5 * Math.sin(a * petals + k * 0.22)
      path += `${i ? 'L' : 'M'}${(50 + r * Math.cos(a)).toFixed(1)} ${(50 + r * Math.sin(a)).toFixed(1)}`
    }
  }
  return path
}
