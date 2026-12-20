import { useEffect, useState } from 'react'
import { api } from '../api'
import type { LeagueProfile, Player, ProfileView, Team } from '../types'
import { SLOT_LABELS } from './slots'
import { WeekTab } from './WeekTab'

type Tab = 'week' | 'roster' | 'standings' | 'settings'


const TAB_LABELS: { [t in Tab]: string } = { week: 'Week', roster: 'Rosters', standings: 'Standings', settings: 'Settings' }

export function LeagueView({ id }: { id: string }) {
  const [view, setView] = useState<ProfileView | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [tab, setTab] = useState<Tab>('week')
  const [teamId, setTeamId] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    api.profile(id).then(setView).catch((e: Error) => setError(e.message))
  }, [id])

  async function run(action: () => Promise<void>) {
    setBusy(true)
    setError(null)
    try {
      await action()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  if (error && !view) return <p className="error">{error}</p>
  if (!view) return <p className="muted">Loading…</p>

  const { profile: p, scoring_format } = view
  const shownId = teamId ?? p.my_team_id ?? p.teams[0]?.team_id
  const team = p.teams.find((t) => t.team_id === shownId)
  const mine = p.teams.find((t) => t.team_id === p.my_team_id)

  return (
    <section>
      <div className="league-head">
        <span className={`badge badge-${p.platform}`}>{p.platform}</span>
        <h1>{p.name}</h1>
        <p className="muted">
          {scoring_format} · {p.settings.num_teams} teams · {p.season}
          {mine && ` · ${mine.record.wins}-${mine.record.losses}${mine.record.ties ? `-${mine.record.ties}` : ''}`}
        </p>
        <div className="row">
          <button className="btn btn-small btn-ghost" disabled={busy}
            onClick={() => run(async () => setView(await api.refresh(p.id)))}>
            {busy ? 'Working…' : 'Refresh'}
          </button>
          <button className="btn btn-small btn-ghost" disabled={busy}
            onClick={() => run(async () => {
              if (!confirm(`Remove ${p.name} from the app? You can import it again later.`)) return
              await api.remove(p.id)
              window.location.hash = '#/'
            })}>
            Remove
          </button>
        </div>
        <p className="muted small">Updated {new Date(p.imported_at).toLocaleString()}</p>
        {error && <p className="error">{error}</p>}
      </div>

      <nav className="tabs">
        {(['week', 'roster', 'standings', 'settings'] as Tab[]).map((t) => (
          <button key={t} className={tab === t ? 'tab active' : 'tab'} onClick={() => setTab(t)}>
            {TAB_LABELS[t]}
          </button>
        ))}
      </nav>

      {tab === 'week' && <WeekTab key={p.imported_at} profileId={p.id} hasTeam={!!p.my_team_id} />}
      {tab === 'roster' && (
        <>
          <div className="row">
            <select value={shownId} onChange={(e) => setTeamId(e.target.value)} aria-label="Team">
              {p.teams.map((t) => (
                <option key={t.team_id} value={t.team_id}>
                  {t.name}{t.team_id === p.my_team_id ? ' (you)' : ''}
                </option>
              ))}
            </select>
            {shownId && shownId !== p.my_team_id && (
              <button className="btn btn-small btn-ghost" disabled={busy}
                onClick={() => run(async () => {
                  await api.setMyTeam(p.id, shownId)
                  setView({ ...view, profile: { ...p, my_team_id: shownId } })
                })}>
                This is my team
              </button>
            )}
          </div>
          {!p.my_team_id && <p className="muted">Pick your team above and tap “This is my team”.</p>}
          {team && <Roster team={team} profile={p} />}
        </>
      )}
      {tab === 'standings' && <Standings profile={p} />}
      {tab === 'settings' && <Settings profile={p} />}
    </section>
  )
}

function PlayerRow({ slot, player }: { slot: string; player: Player | null }) {
  return (
    <li className="player-row">
      <span className="slot">{SLOT_LABELS[slot] ?? slot}</span>
      {player ? (
        <span className="player">
          <span className="player-name">{player.name}</span>
          <span className="muted small">
            {player.position} · {player.nfl_team ?? 'FA'}
          </span>
        </span>
      ) : (
        <span className="muted">Empty</span>
      )}
      {player?.injury_status && <span className={`injury injury-${player.injury_status.toLowerCase()}`}>{shortInjury(player.injury_status)}</span>}
    </li>
  )
}

function shortInjury(status: string) {
  const map: { [s: string]: string } = { Questionable: 'Q', Doubtful: 'D', Out: 'O' }
  return map[status] ?? status
}

function Roster({ team, profile }: { team: Team; profile: LeagueProfile }) {
  const get = (pid: string) => (pid && pid !== '0' ? profile.players[pid] ?? null : null)
  return (
    <div className="panel">
      <h2>Starters</h2>
      <ul className="list">
        {profile.settings.roster_slots.map((slot, i) => (
          <PlayerRow key={i} slot={slot} player={get(team.starters[i])} />
        ))}
      </ul>
      <h2>Bench</h2>
      <ul className="list">
        {team.bench.length === 0 && <li className="muted">Nobody on the bench</li>}
        {team.bench.map((pid) => <PlayerRow key={pid} slot="BN" player={get(pid)} />)}
      </ul>
      {team.reserve.length > 0 && (
        <>
          <h2>Reserve</h2>
          <ul className="list">
            {team.reserve.map((pid) => <PlayerRow key={pid} slot="IR" player={get(pid)} />)}
          </ul>
        </>
      )}
    </div>
  )
}

function Standings({ profile }: { profile: LeagueProfile }) {
  const teams = [...profile.teams].sort(
    (a, b) => b.record.wins - a.record.wins || b.record.points_for - a.record.points_for,
  )
  return (
    <div className="panel">
      <table className="table">
        <thead>
          <tr><th>#</th><th>Team</th><th>W-L</th><th className="num">PF</th><th className="num">PA</th></tr>
        </thead>
        <tbody>
          {teams.map((t, i) => (
            <tr key={t.team_id} className={t.team_id === profile.my_team_id ? 'mine' : ''}>
              <td>{i + 1}</td>
              <td>{t.name}</td>
              <td>{t.record.wins}-{t.record.losses}{t.record.ties ? `-${t.record.ties}` : ''}</td>
              <td className="num">{t.record.points_for.toFixed(1)}</td>
              <td className="num">{t.record.points_against.toFixed(1)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function Settings({ profile }: { profile: LeagueProfile }) {
  const s = profile.settings
  const scoring = Object.entries(s.scoring).filter(([, v]) => v !== 0).sort(([a], [b]) => a.localeCompare(b))
  return (
    <div className="panel">
      <h2>Lineup</h2>
      <p>{s.roster_slots.map((x) => SLOT_LABELS[x] ?? x).join(', ')}</p>
      <p className="muted">{s.bench_slots} bench · {s.reserve_slots} reserve
        {s.playoff_week_start ? ` · playoffs start week ${s.playoff_week_start}` : ''}</p>
      <h2>Scoring</h2>
      <table className="table">
        <tbody>
          {scoring.map(([k, v]) => (
            <tr key={k}><td>{k}</td><td className="num">{v}</td></tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
