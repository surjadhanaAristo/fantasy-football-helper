from app.analysis.lineup import Candidate, optimal_lineup
from app.analysis.projections import derive_stats, project_points
from app.analysis.week import WeekData, build_week_report
from app.models import LeagueSettings
from app.platforms.sleeper import build_profile
from tests.fixtures import sleeper as fx

SLOTS = ["QB", "RB", "WR", "FLEX", "SUPER_FLEX"]


def c(pid, pos, pts):
    return Candidate(pid, pos, pts)


def test_optimal_lineup_fills_flex_with_leftovers():
    players = [c("qb1", "QB", 20), c("qb2", "QB", 18), c("rb1", "RB", 15), c("rb2", "RB", 12),
               c("wr1", "WR", 14), c("wr2", "WR", 9)]
    got = [x.player_id if x else None for x in optimal_lineup(SLOTS, players)]
    assert got == ["qb1", "rb1", "wr1", "rb2", "qb2"]


def test_optimal_lineup_keeps_locked_players_and_current_slots():
    players = [c("rb1", "RB", 15), c("rb2", "RB", 12), c("wr1", "WR", 14), c("wr2", "WR", 13)]
    fixed = {0: c("qb1", "QB", 3)}  # game already started, even though it's a bad score
    got = optimal_lineup(SLOTS, players, fixed, prefer=["qb1", "rb2", "wr1", "rb1", None])
    # rb2 stays in the RB slot it already had; rb1 moves to FLEX instead of swapping slots.
    assert [x.player_id if x else None for x in got] == ["qb1", "rb2", "wr1", "rb1", "wr2"]


def test_derive_stats_buckets():
    out = derive_stats({"pts_allow": 16.4, "yds_allow": 320, "fgm_20_29": 1, "fgm_30_39": 0.5,
                        "def_td": 0.2, "def_fum_td": 0.05})
    assert out["pts_allow_14_20"] == 1 and out["pts_allow_14_17"] == 1 and out["pts_allow_18_21"] == 0
    assert out["yds_allow_300_349"] == 1
    assert out["fgm_0_39"] == 1.5
    assert round(out["int_ret_td"], 2) == 0.15


def test_position_overrides():
    s = LeagueSettings(roster_slots=["DEF"], scoring={"sack": 0.0, "int": 0.0},
                       scoring_by_position={"DEF": {"sack": 1.0, "int": 2.0}}, num_teams=2)
    assert project_points({"sack": 3, "int": 1}, s, "DEF") == 5.0
    assert project_points({"sack": 3, "int": 1}, s, "LB") == 0.0


def row(pos, team, opp, **stats):
    return {"stats": stats, "team": team, "opponent": opp, "player": {"position": pos, "team": team,
                                                                     "first_name": "Free", "last_name": pos}}


def report(**overrides):
    profile = build_profile(fx.LEAGUE, fx.ROSTERS, fx.LEAGUE_USERS, fx.PLAYERS, user_id="u1")
    # Bench a healthy WR so there's a start/sit call to make.
    profile.teams[0].bench = ["8146b"]
    profile.players["8146b"] = profile.players["8146"].model_copy(update={"id": "8146b", "injury_status": None})
    projections = {
        "4046": row("QB", "KC", "DEN", pass_yd=300, pass_td=2),         # 20 pts, game over
        "9509": row("RB", "ATL", "NO", rush_yd=100, rush_td=1),         # 16 pts
        "6794": row("WR", "MIN", "GB", rec=5, rec_yd=50),               # 7.5 pts, questionable
        "8146b": row("WR", "NYJ", "NE", rec=8, rec_yd=100, rec_td=1),   # 20 pts on the bench
        "KC": row("DEF", "KC", "DEN", sack=3),
        "FA1": row("TE", "SF", "SEA", rec=6, rec_yd=70, rec_td=1),      # free agent TE, 16 pts in half PPR
        "4984": row("QB", "BUF", "MIA", pass_yd=250, pass_td=2),        # opponent's QB
    }
    data = WeekData(week=16, projections=projections, to_sleeper_id={"8146b": "8146b"},
                    actual_stats={"4046": {"stats": {"pass_yd": 100}}},
                    game_status={"KC": "complete", "DEN": "complete"},
                    matchup={"opponent_id": "2", "points": 4.0, "opponent_points": 0.0})
    for k, v in overrides.items():
        setattr(data, k, v)
    return build_week_report(profile, data)


def test_week_report():
    r = report()
    qb = r.lineup[0].current
    assert qb.locked and qb.actual == 4.0 and qb.expected == 4.0  # 100 yards * 0.04, game over

    moves = {m.start.name: m for m in r.moves}
    assert "Garrett Wilson" in moves  # 20 projected points should be starting

    assert r.waivers and r.waivers[0].player.position == "TE" and r.waivers[0].gain == 16.0
    assert all(w.player.id != "KC" for w in r.waivers)  # locked/rostered players aren't suggested

    m = r.matchup
    assert m.opponent_name == "sam" and m.opponent_expected == 18.0
    assert 0 < m.win_probability < 1 and m.my_live == 4.0
    assert any("empty" in w for w in r.warnings)
    assert any(w.startswith("Justin Jefferson is questionable") for w in r.warnings)
