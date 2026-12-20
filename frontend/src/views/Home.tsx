import { useEffect, useState } from 'react'
import { api } from '../api'
import type { LeagueSummary } from '../types'

export function Home() {
  const [leagues, setLeagues] = useState<LeagueSummary[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api.profiles().then(setLeagues).catch((e: Error) => setError(e.message))
  }, [])

  if (error) return <p className="error">{error}</p>
  if (!leagues) return <p className="muted">Loading…</p>
  if (leagues.length === 0)
    return (
      <section className="empty">
        <h1>Your leagues</h1>
        <p>No leagues yet. Add your Sleeper leagues to get started.</p>
        <a href="#/add" className="btn">Add leagues</a>
      </section>
    )

  return (
    <section>
      <h1>Your leagues</h1>
      <ul className="cards">
        {leagues.map((lg) => (
          <li key={lg.id}>
            <a className="card" href={`#/league/${encodeURIComponent(lg.id)}`}>
              <span className={`badge badge-${lg.platform}`}>{lg.platform}</span>
              <strong>{lg.name}</strong>
              <span className="muted">
                {lg.my_team_name ?? 'Team not set'} · {lg.num_teams} teams · {lg.season}
              </span>
            </a>
          </li>
        ))}
      </ul>
    </section>
  )
}
