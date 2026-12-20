from app.analysis.scoring import fantasy_points, scoring_format
from app.platforms.sleeper import build_profile
from tests.fixtures import sleeper as fx


def profile():
    return build_profile(fx.LEAGUE, fx.ROSTERS, fx.LEAGUE_USERS, fx.PLAYERS, user_id="u1")


def test_settings_are_converted():
    s = profile().settings
    assert s.roster_slots == ["QB", "RB", "RB", "WR", "WR", "TE", "FLEX", "SUPER_FLEX", "K", "DEF"]
    assert s.bench_slots == 2 and s.reserve_slots == 1
    assert s.is_superflex and s.playoff_week_start == 15 and s.num_teams == 2


def test_teams_and_my_team():
    p = profile()
    mine = p.my_team()
    assert mine.name == "Ari's Aces"
    assert mine.record.wins == 10 and mine.record.points_for == 1500.25
    assert mine.reserve == ["8146"]
    assert mine.bench == []  # every non-IR player is starting
    assert p.teams[1].name == "sam"  # falls back to display name


def test_players():
    p = profile()
    assert p.players["KC"].name == "Kansas City Chiefs"
    assert p.players["6794"].injury_status == "Questionable"
    assert "0" not in p.players


def test_scoring():
    s = profile().settings
    assert scoring_format(s) == "Half PPR, Superflex"
    assert fantasy_points({"rec": 5, "rec_yd": 80, "rec_td": 1, "fumbles": 1}, s) == 16.5


def test_lookup_and_import(client):
    r = client.post("/api/sleeper/leagues", json={"username": "ari"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["user_id"] == "u1" and body["season"] == "2026"
    assert body["leagues"][0]["imported_at"] is None

    r = client.post("/api/sleeper/import", json={"league_id": "L100", "user_id": "u1"})
    assert r.status_code == 200, r.text
    assert r.json()["scoring_format"] == "Half PPR, Superflex"

    listed = client.get("/api/profiles").json()
    assert [p["my_team_name"] for p in listed] == ["Ari's Aces"]
    assert client.post("/api/sleeper/leagues", json={"username": "ari"}).json()["leagues"][0]["imported_at"]

    assert client.post("/api/profiles/sleeper:L100/refresh").status_code == 200
    assert client.put("/api/profiles/sleeper:L100/my-team", json={"team_id": "2"}).json()["my_team_name"] == "sam"
    assert client.delete("/api/profiles/sleeper:L100").status_code == 200
    assert client.get("/api/profiles").json() == []


def test_unknown_user(client):
    r = client.post("/api/sleeper/leagues", json={"username": "nobody"})
    assert r.status_code == 404


def test_week_and_dashboard(client):
    client.post("/api/sleeper/import", json={"league_id": "L100", "user_id": "u1"})
    r = client.get("/api/profiles/sleeper:L100/week")
    assert r.status_code == 200, r.text
    week = r.json()
    assert week["week"] == 16
    qb = week["lineup"][0]["current"]
    assert qb["locked"] and qb["actual"] == 10.0  # 150 yards * 0.04 + 1 TD * 4
    assert week["matchup"]["opponent_name"] == "sam" and week["matchup"]["my_live"] == 12.5
    assert week["waivers"][0]["player"]["id"] == "FA_TE"

    items = client.get("/api/dashboard").json()
    assert len(items) == 1 and items[0]["report"]["week"] == 16 and items[0]["error"] is None


def test_week_needs_a_team(client):
    client.post("/api/sleeper/import", json={"league_id": "L100"})
    r = client.get("/api/profiles/sleeper:L100/week")
    assert r.status_code == 400
    assert client.get("/api/dashboard").json()[0]["error"] == "Pick your team in this league first."
