import { useEffect, useState } from 'react'
import { AddLeagues } from './views/AddLeagues'
import { Home } from './views/Home'
import { LeagueView } from './views/LeagueView'

// Tiny hash router: #/, #/add, #/league/<id>
function useRoute() {
  const [hash, setHash] = useState(window.location.hash)
  useEffect(() => {
    const onChange = () => setHash(window.location.hash)
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])
  return hash.replace(/^#\/?/, '').split('/').map(decodeURIComponent)
}

export default function App() {
  const [page, arg] = useRoute()
  return (
    <>
      <header className="topbar">
        <a href="#/" className="brand">🏈 FF Helper</a>
        <a href="#/add" className="btn btn-small">Add leagues</a>
      </header>
      <main className="container">
        {page === 'add' ? <AddLeagues /> : page === 'league' && arg ? <LeagueView id={arg} /> : <Home />}
      </main>
    </>
  )
}
