// The 3D "file taken apart" scene on the home page.
import {
  BoxGeometry, CanvasTexture, DoubleSide, EdgesGeometry, Group,
  LineBasicMaterial, LineSegments, Mesh, MeshBasicMaterial,
  PerspectiveCamera, PlaneGeometry, Scene, SRGBColorSpace, Vector3,
  WebGLRenderer,
} from 'three'
import { canvas, drawPhoto, random } from './art.js'

const W = 768
const H = 512
const DISTANCE = 10.3 // from the camera to the middle of the stack
// Extra canvas on the left, and above and below, so the light beam is not cut.
const BLEED = 70
const ease = t => (t < 0.5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2)

function paint(background, draw) {
  const [element, ctx] = canvas(W, H)
  ctx.fillStyle = background
  ctx.fillRect(0, 0, W, H)
  draw(ctx)
  return element
}

const DETAILS = [
  'Camera      Pixel 9', 'Taken       2026:12:01 18:04', 'Software    unknown editor',
  'Size        4080 x 3072', 'Location    present', 'Modified    2026:12:09 02:11',
]

function layerPictures() {
  const next = random(3)
  return [
    ['What you see', drawPhoto(W, H, true)],
    ['Pixel patterns', paint('#061233', ctx => {
      for (let x = 0; x < W; x += 16) {
        for (let y = 0; y < H; y += 16) {
          const near = Math.hypot(x - W * 0.3, y - H * 0.2) < 75
          const light = next() * 0.35 + (near ? 0.65 : 0.06)
          ctx.fillStyle = near ? `rgba(255,92,92,${light})` : `rgba(80,140,255,${light})`
          ctx.fillRect(x + 1, y + 1, 14, 14)
        }
      }
    })],
    ['Hidden details', paint('#071a3a', ctx => {
      ctx.font = '26px Consolas, monospace'
      DETAILS.forEach((line, i) => {
        ctx.fillStyle = i === 2 ? '#ffc24b' : '#b9d0ff'
        ctx.fillText(line, 60, 95 + i * 66)
      })
    })],
    ['Digital signature', paint('#06224a', ctx => {
      ctx.strokeStyle = '#6fa2ff'
      ctx.lineWidth = 1.4
      for (let k = 0; k < 30; k++) {
        ctx.beginPath()
        for (let i = 0; i <= 360; i++) {
          const a = (i * Math.PI) / 180
          const r = 70 + k * 4.6 + 22 * Math.sin(a * 10 + k * 0.2)
          ctx.lineTo(W / 2 + r * Math.cos(a), H / 2 + r * Math.sin(a))
        }
        ctx.stroke()
      }
    })],
    ['SHA-256 hash', paint('#0a2c66', ctx => {
      ctx.font = '600 38px Consolas, monospace'
      ctx.fillStyle = '#dbe7ff'
      for (let y = 0; y < 8; y++) {
        for (let x = 0; x < 8; x++) {
          const byte = ((next() * 256) | 0).toString(16).padStart(2, '0')
          ctx.fillText(byte, 74 + x * 80, 82 + y * 54)
        }
      }
    })],
  ]
}

export function startLayers(element, labelBox) {
  const renderer = new WebGLRenderer({ canvas: element, antialias: true, alpha: true })
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2))
  const scene = new Scene()
  const camera = new PerspectiveCamera(32, 1, 0.1, 100)
  const stack = new Group()
  scene.add(stack)

  const outline = (geometry, color) =>
    new LineSegments(new EdgesGeometry(geometry), new LineBasicMaterial({ color }))

  const plates = layerPictures().map(([name, picture], i) => {
    const map = new CanvasTexture(picture)
    map.colorSpace = SRGBColorSpace
    map.anisotropy = 8
    const top = new MeshBasicMaterial({ map, transparent: true, opacity: i ? 0.94 : 1 })
    const side = new MeshBasicMaterial({ color: i ? 0x16418f : 0xe8eefc })
    const plate = new Mesh(new BoxGeometry(3.3, 0.07, 2.2), [side, side, top, side, side, side])
    plate.add(outline(plate.geometry, 0x5c93ff))
    stack.add(plate)
    const label = document.createElement('span')
    label.textContent = name
    labelBox.append(label)
    return { plate, label }
  })

  const beam = new Mesh(new PlaneGeometry(3.9, 2.8), new MeshBasicMaterial({
    color: 0x3d7bff, transparent: true, opacity: 0.2, side: DoubleSide, depthWrite: false,
  }))
  beam.rotation.x = -Math.PI / 2
  beam.add(outline(beam.geometry, 0x9dc0ff))
  stack.add(beam)

  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches
  const mouse = { x: 0, y: 0, toX: 0, toY: 0 }
  const corner = new Vector3()
  let frame = 0
  let visible = true
  let width = 0
  let height = 0
  let shift = 0
  let gap = 36

  function draw(now) {
    const t = calm ? 5 : now / 1000
    mouse.x += (mouse.toX - mouse.x) * 0.05
    mouse.y += (mouse.toY - mouse.y) * 0.05
    const cycle = t % 12
    let open = 1
    if (cycle < 0.6) open = 0
    else if (cycle < 2.2) open = ease((cycle - 0.6) / 1.6)
    else if (cycle > 10.6) open = 1 - ease((cycle - 10.6) / 1.4)

    stack.rotation.y = -0.62 + mouse.x * 0.28 + Math.sin(t * 0.25) * 0.06
    stack.position.x = shift
    camera.position.set(0, 4.3 - mouse.y * 0.8, 9.4)
    camera.lookAt(0, -0.06, 0)
    stack.updateMatrixWorld()
    camera.updateMatrixWorld()

    plates.forEach(({ plate, label }, i) => {
      plate.position.y = (2 - i) * (0.1 + 0.78 * open)
        + Math.sin(t * 0.9 + i * 0.8) * 0.025 * open
      plate.updateMatrixWorld()
      corner.set(1.65, 0, -1.1).applyMatrix4(plate.matrixWorld).project(camera)
      const x = ((corner.x + 1) / 2) * width + gap
      const y = ((1 - corner.y) / 2) * height
      label.style.transform = `translate(${x}px, ${y}px) translateY(-50%)`
      label.style.opacity = Math.max(0, open * 1.6 - 0.6)
    })
    beam.position.y = Math.cos(t * 1.1) * (0.35 + 1.7 * open)
    renderer.render(scene, camera)
    if (!calm && visible) frame = requestAnimationFrame(draw)
  }

  const resize = new ResizeObserver(() => {
    width = element.clientWidth
    height = element.clientHeight
    if (!width || !height) return
    renderer.setSize(width, height, false)
    // Make the stack as large as the box allows, with room for the labels.
    const room = width - BLEED
    gap = room > 560 ? 36 : 22
    const labels = getComputedStyle(labelBox).display === 'none' ? 0
      : gap + 8 + Math.max(...plates.map(({ label }) => label.offsetWidth))
    const unit = Math.min((room - labels) / 3.9, (height - 2 * BLEED) / 5.15)
    shift = (width / 2 - labels) / unit - 1.95
    if (!labels) shift = BLEED / 2 / unit
    camera.fov = (2 * Math.atan(height / (2 * unit * DISTANCE)) * 180) / Math.PI
    camera.aspect = width / height
    camera.updateProjectionMatrix()
    if (calm) draw(0)
  })
  resize.observe(element)

  // Pause when the scene is scrolled away, to save battery.
  const watch = new IntersectionObserver(([entry]) => {
    cancelAnimationFrame(frame)
    visible = entry.isIntersecting
    if (visible) frame = requestAnimationFrame(draw)
  })
  watch.observe(element)

  const move = event => {
    mouse.toX = (event.clientX / innerWidth) * 2 - 1
    mouse.toY = (event.clientY / innerHeight) * 2 - 1
  }
  addEventListener('pointermove', move)

  return () => {
    visible = false
    cancelAnimationFrame(frame)
    resize.disconnect()
    watch.disconnect()
    removeEventListener('pointermove', move)
    labelBox.replaceChildren()
    scene.traverse(item => {
      item.geometry?.dispose()
      for (const material of [item.material].flat()) {
        material?.map?.dispose()
        material?.dispose()
      }
    })
    renderer.dispose()
  }
}
