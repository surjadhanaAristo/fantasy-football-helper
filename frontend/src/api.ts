import type { DashboardItem, LeagueSummary, ProfileView, SleeperLookupResult, WeekReport } from './types'

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api${path}`, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...init?.headers },
  })
  if (!res.ok) {
    let message = `Request failed (${res.status})`
    try {
      const body = await res.json()
      if (typeof body.detail === 'string') message = body.detail
    } catch {
      // keep the generic message
    }
    throw new Error(message)
  }
  return res.json() as Promise<T>
}

const post = (body: unknown) => ({ method: 'POST', body: JSON.stringify(body) })
const enc = encodeURIComponent

export const api = {
  dashboard: () => call<DashboardItem[]>('/dashboard'),
  profiles: () => call<LeagueSummary[]>('/profiles'),
  profile: (id: string) => call<ProfileView>(`/profiles/${enc(id)}`),
  week: (id: string, week?: number) =>
    call<WeekReport>(`/profiles/${enc(id)}/week${week ? `?week=${week}` : ''}`),
  refresh: (id: string) => call<ProfileView>(`/profiles/${enc(id)}/refresh`, { method: 'POST' }),
  remove: (id: string) => call<{ deleted: string }>(`/profiles/${enc(id)}`, { method: 'DELETE' }),
  setMyTeam: (id: string, teamId: string) =>
    call<LeagueSummary>(`/profiles/${enc(id)}/my-team`, { method: 'PUT', body: JSON.stringify({ team_id: teamId }) }),
  sleeperLeagues: (username: string) => call<SleeperLookupResult>('/sleeper/leagues', post({ username })),
  espnImport: (body: { league: string; espn_s2?: string; swid?: string }) =>
    call<ProfileView>('/espn/import', post(body)),
  sleeperImport: (leagueId: string, userId: string) =>
    call<ProfileView>('/sleeper/import', post({ league_id: leagueId, user_id: userId })),
}
