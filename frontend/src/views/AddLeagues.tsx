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

      <EspnPanel />
    </section>
  )
}

function EspnPanel() {
  const [league, setLeague] = useState('')
  const [isPrivate, setIsPrivate] = useState(false)
  const [espnS2, setEspnS2] = useState('')
  const [swid, setSwid] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [imported, setImported] = useState<{ id: string; name: string } | null>(null)

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!league.trim()) return
    setBusy(true)
    setError(null)
    setImported(null)
    try {
      const { profile } = await api.espnImport({
        league: league.trim(),
        ...(isPrivate ? { espn_s2: espnS2.trim(), swid: swid.trim() } : {}),
      })
      setImported({ id: profile.id, name: profile.name })
      setEspnS2('')
      setSwid('')
    } catch (err) {
      const message = (err as Error).message
      setError(message)
      if (/private/i.test(message)) setIsPrivate(true) // also covers ESPN's not-found answer
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="panel">
      <h2>ESPN</h2>
      <form onSubmit={submit} className="stack">
        <input
          value={league}
          onChange={(e) => setLeague(e.target.value)}
          placeholder="League URL or league ID"
          autoCapitalize="none"
          autoCorrect="off"
          aria-label="ESPN league URL or ID"
        />
        <label className="check">
          <input type="checkbox" checked={isPrivate} onChange={(e) => setIsPrivate(e.target.checked)} />
          Private league (most are)
        </label>
        {isPrivate && (
          <>
            <input value={espnS2} onChange={(e) => setEspnS2(e.target.value)} placeholder="espn_s2 cookie"
              autoCapitalize="none" autoCorrect="off" aria-label="espn_s2 cookie" />
            <input value={swid} onChange={(e) => setSwid(e.target.value)} placeholder="SWID cookie, like {XXXX-...}"
              autoCapitalize="none" autoCorrect="off" aria-label="SWID cookie" />
            <details className="help">
              <summary>Where do I find these?</summary>
              <ol>
                <li>On a computer, sign in at fantasy.espn.com in Chrome.</li>
                <li>Open the developer tools (View, then Developer, then Developer Tools).</li>
                <li>Go to Application, then Cookies, then https://fantasy.espn.com.</li>
                <li>Copy the values of <code>espn_s2</code> and <code>SWID</code>.</li>
              </ol>
              <p>They're saved only in this app's own database and are never shown again. They also let the app
                find your team automatically.</p>
            </details>
          </>
        )}
        <button className="btn" disabled={busy || (isPrivate && (!espnS2.trim() || !swid.trim()))}>
          {busy ? 'Importing…' : 'Import league'}
        </button>
      </form>
      {error && <p className="error">{error}</p>}
      {imported && (
        <p>
          Imported {imported.name}.{' '}
          <a className="link" href={`#/league/${encodeURIComponent(imported.id)}`}>Open it</a>
        </p>
      )}
    </div>
  )
}
