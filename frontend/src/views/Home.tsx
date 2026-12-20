import { useEffect, useState } from 'react'
import { api } from '../api'
import type { DashboardItem, LeagueSummary } from '../types'

export function Home() {
  const [leagues, setLeagues] = useState<LeagueSummary[] | null>(null)
  const [weekly, setWeekly] = useState<{ [id: string]: DashboardItem }>({})
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    // Show the saved leagues right away, then fill in this week's numbers, which take longer.
    api.profiles().then(setLeagues).catch((e: Error) => setError(e.message))
    api.dashboard()
      .then((items) => setWeekly(Object.fromEntries(items.map((i) => [i.league.id, i]))))
      .catch(() => {})
  }, [])

  if (error) return <p className="error">{error}</p>
  if (!leagues) return <p className="muted">Loading…</p>
  if (leagues.length === 0)
    return (
      <section className="empty">
        <h1>Your leagues</h1>
        <p>No leagues yet. Add your Sleeper or ESPN leagues to get started.</p>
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
              <WeekSummary item={weekly[lg.id]} />
            </a>
          </li>
        ))}
      </ul>
    </section>
  )
}

function WeekSummary({ item }: { item?: DashboardItem }) {
  if (!item) return <span className="muted small">Loading this week…</span>
  if (item.error || !item.report) return <span className="muted small">{item.error}</span>
  const r = item.report
  const m = r.matchup
  const gain = r.moves.reduce((sum, mv) => sum + mv.gain, 0)
  const live = m && m.my_live !== null && (m.my_live > 0 || (m.opponent_live ?? 0) > 0)
  return (
    <div className="summary">
      {m && (
        <div className="summary-row">
          <span>Week {r.week} vs {m.opponent_name}</span>
          <strong>
            {live ? `${m.my_live!.toFixed(1)}–${m.opponent_live!.toFixed(1)}` : `${m.my_expected.toFixed(1)}–${m.opponent_expected.toFixed(1)}`}
            {' · '}{Math.round(m.win_probability * 100)}%
          </strong>
        </div>
      )}
      <div className="summary-row small">
        {r.moves.length > 0
          ? <span className="warn-text">{r.moves.length} lineup move{r.moves.length > 1 ? 's' : ''} (+{gain.toFixed(1)})</span>
          : <span className="good">Lineup set</span>}
        {r.warnings.length > 0 && <span className="warn-text">⚠️ {r.warnings.length}</span>}
      </div>
    </div>
  )
}
