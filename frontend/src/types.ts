// Mirrors backend/app/models.py.

export type Platform = 'sleeper' | 'espn'

export interface Player {
  id: string
  name: string
  position: string | null
  nfl_team: string | null
  injury_status: string | null
}

export interface Record {
  wins: number
  losses: number
  ties: number
  points_for: number
  points_against: number
}

export interface Team {
  team_id: string
  name: string
  owner_name: string | null
  record: Record
  starters: string[]
  bench: string[]
  reserve: string[]
}

export interface LeagueSettings {
  roster_slots: string[]
  bench_slots: number
  reserve_slots: number
  scoring: { [stat: string]: number }
  num_teams: number
  playoff_week_start: number | null
  is_superflex: boolean
}

export interface LeagueProfile {
  id: string
  platform: Platform
  league_id: string
  season: string
  name: string
  settings: LeagueSettings
  my_team_id: string | null
  teams: Team[]
  players: { [id: string]: Player }
  imported_at: string
}

export interface LeagueSummary {
  id: string
  platform: Platform
  league_id: string
  season: string
  name: string
  num_teams: number
  my_team_name: string | null
  imported_at: string | null
}

export interface ProfileView {
  profile: LeagueProfile
  scoring_format: string
}

export interface SleeperLookupResult {
  user_id: string
  display_name: string
  season: string
  leagues: LeagueSummary[]
}
