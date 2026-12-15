/* oxlint-disable react/only-export-components */
import { createContext, useCallback, useContext, useMemo, useState } from 'react'

const Results = createContext(null)
const KEY = 'trustchain-results'

// Results stay in this browser tab only. File contents are never stored.
function load() {
  try {
    return JSON.parse(sessionStorage.getItem(KEY)) || []
  } catch {
    return []
  }
}

function save(items) {
  try {
    sessionStorage.setItem(KEY, JSON.stringify(items))
  } catch {
    // Storage is full or blocked: results still work until a refresh.
  }
}

export function ResultsProvider({ children }) {
  const [items, setItems] = useState(load)
  const [previews, setPreviews] = useState({})
  const [batches, setBatches] = useState(() => {
    try {
      return JSON.parse(sessionStorage.getItem('trustchain-batches')) || []
    } catch {
      return []
    }
  })

  const addBatch = useCallback(batch => {
    setBatches(old => {
      const next = [batch, ...old]
      try {
        sessionStorage.setItem('trustchain-batches', JSON.stringify(next))
      } catch {}
      return next
    })
  }, [])

  const add = useCallback((results, file) => {
    setItems(old => {
      const next = [...results, ...old]
      save(next)
      return next
    })
    if (results.length === 1 && file?.type.startsWith('image/')) {
      const url = URL.createObjectURL(file)
      setPreviews(old => ({ ...old, [results[0].file_id]: url }))
    }
  }, [])

  const clear = useCallback(() => {
    setItems([])
    save([])
    setBatches([])
    try {
      sessionStorage.removeItem('trustchain-batches')
    } catch {}
    setPreviews(old => {
      Object.values(old).forEach(url => URL.revokeObjectURL(url))
      return {}
    })
  }, [])

  const value = useMemo(
    () => ({ items, previews, batches, addBatch, add, clear }), [items, previews, batches, addBatch, add, clear])
  return <Results.Provider value={value}>{children}</Results.Provider>
}

export const useResults = () => useContext(Results)
