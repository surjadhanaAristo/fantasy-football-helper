import { useEffect, useState } from 'react'
import { api } from '../api'
import type { LineupSlot, ProjectedPlayer, WeekReport } from '../types'
import { SLOT_LABELS } from './slots'

const fmt = (n: number | null | undefined) => (n ?? 0).toFixed(1)

export function WeekTab({ profileId, hasTeam }: { profileId: string; hasTeam: boolean }) {
  const [week, setWeek] = useState<number | undefined>(undefined)
  const [currentWeek, setCurrentWeek] = useState<number | null>(null)
  // The last answer, tagged with the week it was for, so a newer request can tell it's stale.
  const [result, setResult] = useState<{ week?: number; report?: WeekReport; error?: string } | null>(null)

  useEffect(() => {
    if (!hasTeam) return
    let stale = false
    api.week(profileId, week)
      .then((r) => {
        if (stale) return
        setResult({ week, report: r })
        if (week === undefined) setCurrentWeek(r.week)
      })
      .catch((e: Error) => !stale && setResult({ week, error: e.message }))
    return () => { stale = true }
  }, [profileId, week, hasTeam])

  const loading = !result || result.week !== week
  const report = result?.report
  const error = result && result.week === week ? result.error : undefined

  if (!hasTeam) return <p className="muted">Pick your team on the Rosters tab first.</p>
  if (error) return <p className="error">{error}</p>
  if (!report) return <p className="muted">Crunching projections…</p>

  const shownWeek = report.week
  return (
    <div className={loading ? 'loading' : ''}>
      {currentWeek !== null && (
        <div className="row">
          <div className="segmented">
            <button className={shownWeek === currentWeek ? 'active' : ''} onClick={() => setWeek(currentWeek)}>
              Week {currentWeek}
            </button>
            <button className={shownWeek === currentWeek + 1 ? 'active' : ''} onClick={() => setWeek(currentWeek + 1)}>
              Week {currentWeek + 1}
            </button>
          </div>
        </div>
      )}

      {report.matchup && <MatchupCard report={report} />}

      {report.warnings.length > 0 && (
        <div className="panel panel-warn">
          {report.warnings.map((w) => <p key={w}>⚠️ {w}</p>)}
        </div>
      )}

      <div className="panel">
        <h2>Lineup moves</h2>
        {report.moves.length === 0 ? (
          <p className="good">✓ Your lineup is already the best one available.</p>
        ) : (
          <>
            <ul className="list">
              {report.moves.map((m) => (
                <li key={m.start.id} className="move">
                  <div>
                    <div><span className="tag-in">Start</span> {m.start.name} <span className="muted small">{fmt(m.start.expected)}</span></div>
                    {m.bench && (
                      <div><span className="tag-out">Sit</span> {m.bench.name} <span className="muted small">{fmt(m.bench.expected)}</span></div>
                    )}
                  </div>
                  <span className={m.gain >= 1 ? 'gain' : 'gain gain-small'}>+{fmt(m.gain)}</span>
                </li>
              ))}
            </ul>
            <p className="muted small">
              Projected {fmt(report.expected_current)} now, {fmt(report.expected_best)} with these moves.
              {report.moves.some((m) => m.gain < 1) && ' Gains under 1 point are close calls.'}
            </p>
          </>
        )}
      </div>

      <div className="panel">
        <h2>Your lineup</h2>
        <ul className="list">
          {report.lineup.map((l, i) => <LineupRow key={i} slot={l} />)}
        </ul>
        <h2>Bench</h2>
        <ul className="list">
          {report.bench.map((p) => <PlayerLine key={p.id} slot="BN" player={p} />)}
        </ul>
      </div>

      <div className="panel">
        <h2>Waiver pickups</h2>
        {report.waivers.length === 0 ? (
          <p className="muted">No free agent would improve your lineup this week.</p>
        ) : (
          <ul className="list">
            {report.waivers.map((w) => (
              <li key={w.player.id} className="move">
                <div>
                  <div>{w.player.name} <span className="muted small">{w.player.position} · {w.player.nfl_team} vs {w.player.opponent}</span></div>
                  <div className="muted small">
                    Projects {fmt(w.player.projected)}{w.replaces ? `, would start over ${w.replaces.name}` : ''}
                  </div>
                </div>
                <span className="gain">+{fmt(w.gain)}</span>
              </li>
            ))}
          </ul>
        )}
        <p className="muted small">Players on no roster in this league whose games haven't started.</p>
      </div>
    </div>
  )
}

function MatchupCard({ report }: { report: WeekReport }) {
  const m = report.matchup!
  const pct = Math.round(m.win_probability * 100)
  const live = m.my_live !== null && (m.my_live > 0 || (m.opponent_live ?? 0) > 0)
  return (
    <div className="panel matchup">
      <div className="vs">
        <div>
          <div className="muted small">You</div>
          <div className="score">{live ? fmt(m.my_live) : fmt(m.my_expected)}</div>
          <div className="muted small">{live ? `→ ${fmt(m.my_expected)} expected` : 'projected'}</div>
        </div>
        <div className="muted">vs</div>
        <div>
          <div className="muted small">{m.opponent_name}</div>
          <div className="score">{live ? fmt(m.opponent_live) : fmt(m.opponent_expected)}</div>
          <div className="muted small">{live ? `→ ${fmt(m.opponent_expected)} expected` : 'projected'}</div>
        </div>
      </div>
      <div className="winbar" aria-label={`${pct}% chance to win`}>
        <div style={{ width: `${pct}%` }} />
      </div>
      <p className="small">
        <strong>{pct}%</strong> chance to win
        {m.my_best_expected > m.my_expected + 0.5 && ' with the moves below'}
      </p>
      <details className="help">
        <summary>{m.opponent_name}'s lineup</summary>
        <ul className="list">
          {m.opponent_lineup.map((p, i) => (
            <PlayerLine key={i} slot={report.lineup[i]?.slot ?? ''} player={p} />
          ))}
        </ul>
      </details>
    </div>
  )
}

function LineupRow({ slot }: { slot: LineupSlot }) {
  const changed = slot.best && slot.current?.id !== slot.best.id
  return (
    <>
      <PlayerLine slot={slot.slot} player={slot.current} dim={!!changed} />
      {changed && <PlayerLine slot="→" player={slot.best} highlight />}
    </>
  )
}

function PlayerLine({ slot, player, dim, highlight }: {
  slot: string; player: ProjectedPlayer | null; dim?: boolean; highlight?: boolean
}) {
  return (
    <li className={`player-row${dim ? ' dim' : ''}${highlight ? ' highlight' : ''}`}>
      <span className="slot">{SLOT_LABELS[slot] ?? slot}</span>
      {player ? (
        <>
          <span className="player">
            <span className="player-name">{player.locked && '🔒 '}{player.name}</span>
            <span className="muted small">
              {player.position} · {player.nfl_team ?? 'FA'}{player.opponent ? ` vs ${player.opponent}` : ''}
              {player.note ? ` · ${player.note}` : ''}
            </span>
          </span>
          <span className="pts">
            <strong>{fmt(player.actual ?? player.projected)}</strong>
            <span className="muted small">{player.actual !== null ? `proj ${fmt(player.projected)}` : 'proj'}</span>
          </span>
        </>
      ) : (
        <span className="muted">Empty</span>
      )}
    </li>
  )
}
