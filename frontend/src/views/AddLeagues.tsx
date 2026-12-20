import { useState, type FormEvent } from 'react'
import { api } from '../api'
import type { SleeperLookupResult } from '../types'

const USERNAME_KEY = 'ffh.sleeperUsername'

export function AddLeagues() {
  const [username, setUsername] = useState(localStorage.getItem(USERNAME_KEY) ?? '')
  const [result, setResult] = useState<SleeperLookupResult | null>(null)
  const [busy, setBusy] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  async function lookup(e: FormEvent) {
    e.preventDefault()
    if (!username.trim()) return
    setBusy('lookup')
    setError(null)
    try {
      const r = await api.sleeperLeagues(username.trim())
      localStorage.setItem(USERNAME_KEY, username.trim())
      setResult(r)
    } catch (err) {
      setError((err as Error).message)
      setResult(null)
    } finally {
      setBusy(null)
    }
  }

  async function importLeague(leagueId: string) {
    if (!result) return
    setBusy(leagueId)
    setError(null)
    try {
      const { profile } = await api.sleeperImport(leagueId, result.user_id)
      setResult({
        ...result,
        leagues: result.leagues.map((lg) =>
          lg.league_id === leagueId ? { ...lg, imported_at: profile.imported_at } : lg,
        ),
      })
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setBusy(null)
    }
  }

  return (
    <section>
      <h1>Add leagues</h1>

      <div className="panel">
        <h2>Sleeper</h2>
        <form onSubmit={lookup} className="row">
          <input
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            placeholder="Sleeper username"
            autoCapitalize="none"
            autoCorrect="off"
            aria-label="Sleeper username"
          />
          <button className="btn" disabled={busy !== null}>
            {busy === 'lookup' ? 'Finding…' : 'Find leagues'}
          </button>
        </form>
        {error && <p className="error">{error}</p>}

        {result && (
          <>
            <p className="muted">
              {result.leagues.length} league{result.leagues.length === 1 ? '' : 's'} for {result.display_name} in{' '}
              {result.season}
            </p>
            <ul className="list">
              {result.leagues.map((lg) => (
                <li key={lg.id} className="list-row">
                  <div>
                    <strong>{lg.name}</strong>
                    <div className="muted">{lg.num_teams} teams</div>
                  </div>
                  {lg.imported_at ? (
                    <a className="btn btn-small btn-ghost" href={`#/league/${encodeURIComponent(lg.id)}`}>
                      Open
                    </a>
                  ) : (
                    <button className="btn btn-small" disabled={busy !== null} onClick={() => importLeague(lg.league_id)}>
                      {busy === lg.league_id ? 'Importing…' : 'Import'}
                    </button>
                  )}
                </li>
              ))}
            </ul>
          </>
        )}
      </div>

      <div className="panel muted">
        <h2>ESPN</h2>
        <p>Coming next.</p>
      </div>
    </section>
  )
}
