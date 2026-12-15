import { ScanLine } from 'lucide-react'
import { useEffect, useRef } from 'react'
import { Link, NavLink, useLocation } from 'react-router-dom'
import { useResults } from './results.jsx'

function Logo() {
  return (
    <Link to="/" className="logo" aria-label="TRUSTCHAIN, home page">
      <svg viewBox="0 0 32 32" aria-hidden="true">
        <path d="M16 5l11 5.500-11 5.500-11-5.500z" />
        <path className="b" d="M5 16l11 5.500 11-5.500M5 21.500l11 5.500 11-5.500" />
      </svg>
      <span>TRUST<span style={{ color: "#df2531" }}>CHAIN</span></span>
    </Link>
  )
}

export default function Header() {
  const { pathname } = useLocation()
  const { items } = useResults()
  const links = useRef(null)
  const beam = useRef(null)

  // The blue beam sits under the open page and follows the mouse.
  function moveBeam(target) {
    const link = target || links.current.querySelector('.active')
    beam.current.style.opacity = link ? 1 : 0
    if (!link) return
    beam.current.style.width = `${link.offsetWidth}px`
    beam.current.style.transform = `translateX(${link.offsetLeft}px)`
  }

  useEffect(() => {
    moveBeam()
    // Link widths change when the font loads or the window is resized.
    const resize = new ResizeObserver(() => moveBeam())
    for (const link of links.current.querySelectorAll('a')) resize.observe(link)
    return () => resize.disconnect()
  }, [pathname, items.length])

  const follow = {
    onPointerEnter: event => moveBeam(event.currentTarget),
    onFocus: event => moveBeam(event.currentTarget),
    onBlur: () => moveBeam(),
  }

  return (
    <header className="top">
      <div className="wrap">
        <Logo />
        <nav aria-label="Main">
          <div className="links" ref={links} onPointerLeave={() => moveBeam()}>
            <NavLink to="/" end className="home-link" {...follow}>Home</NavLink>
            <NavLink to="/results" {...follow}>
              Results
              {items.length > 0 && (
                <span className="count" aria-label={`${items.length} files`}>{items.length}</span>
              )}
            </NavLink>
            <NavLink to="/how-it-works" {...follow}>How it works</NavLink>
            <i ref={beam} className="nav-beam" aria-hidden="true" />
          </div>
          <NavLink to="/scan" className="scan-link">
            <ScanLine size={18} aria-hidden="true" />Scan
          </NavLink>
        </nav>
      </div>
    </header>
  )
}
