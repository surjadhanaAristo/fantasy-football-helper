"""Hand-made responses in the shape Sleeper's API returns (see docs.sleeper.com)."""

STATE = {"season": "2026", "league_season": "2026", "week": 16, "display_week": 16, "season_type": "regular"}

USER = {"user_id": "u1", "username": "ari", "display_name": "ari", "avatar": None}

LEAGUE = {
    "league_id": "L100",
    "name": "Sunday Crew",
    "season": "2026",
    "total_rosters": 2,
    "roster_positions": ["QB", "RB", "RB", "WR", "WR", "TE", "FLEX", "SUPER_FLEX", "K", "DEF", "BN", "BN", "IR"],
    "scoring_settings": {"pass_yd": 0.04, "pass_td": 4, "rush_yd": 0.1, "rush_td": 6, "rec": 0.5,
                         "rec_yd": 0.1, "rec_td": 6, "pass_int": -2},
    "settings": {"playoff_week_start": 15, "reserve_slots": 1},
}

USER_LEAGUES = [{"league_id": "L100", "name": "Sunday Crew", "season": "2026", "total_rosters": 2}]

LEAGUE_USERS = [
    {"user_id": "u1", "display_name": "ari", "metadata": {"team_name": "  Ari's Aces "}},
    {"user_id": "u2", "display_name": "sam", "metadata": {"team_name": "   "}},
]

ROSTERS = [
    {"roster_id": 1, "owner_id": "u1", "co_owners": None,
     "players": ["4046", "9509", "6794", "8146", "KC"],
     "starters": ["4046", "9509", "0", "6794", "0", "0", "0", "0", "0", "KC"],
     "reserve": ["8146"], "taxi": None,
     "settings": {"wins": 10, "losses": 3, "ties": 0, "fpts": 1500, "fpts_decimal": 25,
                  "fpts_against": 1400, "fpts_against_decimal": 5}},
    {"roster_id": 2, "owner_id": "u2", "players": ["4984"], "starters": ["4984"], "reserve": [],
     "settings": {"wins": 3, "losses": 10}},
]

PLAYERS = {
    "4046": {"full_name": "Patrick Mahomes", "position": "QB", "team": "KC", "injury_status": None},
    "9509": {"full_name": "Bijan Robinson", "position": "RB", "team": "ATL", "injury_status": None},
    "6794": {"full_name": "Justin Jefferson", "position": "WR", "team": "MIN", "injury_status": "Questionable"},
    "8146": {"full_name": "Garrett Wilson", "position": "WR", "team": "NYJ", "injury_status": "IR"},
    "4984": {"full_name": "Josh Allen", "position": "QB", "team": "BUF"},
    "KC": {"first_name": "Kansas City", "last_name": "Chiefs", "position": "DEF", "team": "KC"},
}

MATCHUPS = [
    {"roster_id": 1, "matchup_id": 3, "points": 12.5},
    {"roster_id": 2, "matchup_id": 3, "points": 8.0},
]


def _proj(pid, pos, team, opp, **stats):
    return {"player_id": pid, "team": team, "opponent": opp, "stats": stats,
            "player": {"position": pos, "team": team, "first_name": "P", "last_name": pid}}


PROJECTIONS = [
    _proj("4046", "QB", "KC", "DEN", pass_yd=280, pass_td=2),
    _proj("9509", "RB", "ATL", "NO", rush_yd=90, rush_td=1),
    _proj("6794", "WR", "MIN", "GB", rec=6, rec_yd=80),
    _proj("4984", "QB", "BUF", "MIA", pass_yd=250, pass_td=2),
    _proj("KC", "DEF", "KC", "DEN", sack=2),
    _proj("FA_TE", "TE", "SF", "SEA", rec=5, rec_yd=60),
]
STATS = [{"player_id": "4046", "stats": {"pass_yd": 150, "pass_td": 1}}]
SCHEDULE = [
    {"week": 16, "home": "KC", "away": "DEN", "status": "in_game"},
    {"week": 16, "home": "ATL", "away": "NO", "status": "pre_game"},
]
