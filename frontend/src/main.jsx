import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import '@fontsource-variable/instrument-sans'
import '@fontsource-variable/jetbrains-mono'
import './styles.css'
import App from './App.jsx'
import { ResultsProvider } from './results.jsx'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <BrowserRouter>
      <ResultsProvider>
        <App />
      </ResultsProvider>
    </BrowserRouter>
  </StrictMode>,
)
