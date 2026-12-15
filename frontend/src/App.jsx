import { useEffect } from 'react'
import { Link, Route, Routes, useLocation } from 'react-router-dom'
import Header from './Header.jsx'
import Home from './home/Home.jsx'
import Scan from './pages/Scan.jsx'
import Dashboard from './pages/Dashboard.jsx'
import FileDetail from './pages/FileDetail.jsx'
import HowItWorks from './pages/HowItWorks.jsx'

function NotFound() {
  return (
    <div className="wrap page empty">
      <h1>Page not found</h1>
      <Link className="btn" to="/">Go to the home page</Link>
    </div>
  )
}

export default function App() {
  const { pathname } = useLocation()
  // Braces matter: newer browsers return a promise from scrollTo, and React
  // would try to run it as a clean-up function.
  useEffect(() => { window.scrollTo(0, 0) }, [pathname])

  return (
    <>
      <Header />
      <main>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/scan" element={<Scan />} />
          <Route path="/results" element={<Dashboard />} />
          <Route path="/results/:id" element={<FileDetail />} />
          <Route path="/how-it-works" element={<HowItWorks />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </main>
      <footer className="wrap foot">
        <span>TRUSTCHAIN, Information Security project</span>
        <span>Maira Tehreem and Noor Fatima</span>
      </footer>
    </>
  )
}
