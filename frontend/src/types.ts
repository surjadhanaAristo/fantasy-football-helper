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

// Mirrors backend/app/analysis/week.py.

export interface ProjectedPlayer {
  id: string
  name: string
  position: string | null
  nfl_team: string | null
  opponent: string | null
  injury_status: string | null
  projected: number
  actual: number | null
  expected: number
  game_status: 'pre_game' | 'in_game' | 'complete'
  locked: boolean
  note: string | null
}

export interface LineupSlot {
  slot: string
  current: ProjectedPlayer | null
  best: ProjectedPlayer | null
}

export interface Move {
  start: ProjectedPlayer
  bench: ProjectedPlayer | null
  slot: string
  gain: number
}

export interface WaiverPick {
  player: ProjectedPlayer
  gain: number
  replaces: ProjectedPlayer | null
}

export interface Matchup {
  opponent_name: string
  my_expected: number
  my_best_expected: number
  opponent_expected: number
  win_probability: number
  my_live: number | null
  opponent_live: number | null
  opponent_lineup: (ProjectedPlayer | null)[]
}

export interface WeekReport {
  profile_id: string
  season: string
  week: number
  team_name: string
  expected_current: number
  expected_best: number
  lineup: LineupSlot[]
  moves: Move[]
  warnings: string[]
  bench: ProjectedPlayer[]
  waivers: WaiverPick[]
  matchup: Matchup | null
}

export interface DashboardItem {
  league: LeagueSummary
  report: WeekReport | null
  error: string | null
}
