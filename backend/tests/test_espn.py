from datetime import date

import pytest
import respx
from httpx import Response

from app.analysis.scoring import scoring_format
from app.platforms.espn import EspnError, build_profile, default_season, parse_league_id
from tests.fixtures import espn as fx

ESPN = "https://lm-api-reads.fantasy.espn.com/apis/v3/games/ffl/seasons/2026/segments/0/leagues/555"


def test_settings():
    s = build_profile(fx.LEAGUE).settings
    assert s.roster_slots == ["QB", "RB", "RB", "WR", "WR", "TE", "FLEX", "K", "DEF"]
    assert s.bench_slots == 2 and s.reserve_slots == 1 and s.playoff_week_start == 15
    assert s.scoring["pass_yd"] == 0.04 and s.scoring["rec"] == 1
    assert s.scoring_by_position == {"TE": {"rec": 1.5}, "DEF": {"sack": 1.0}}
    assert s.scoring["fgm_0_39"] == 3 and s.scoring["espn_999"] == 2
    assert scoring_format(s) == "PPR + TE premium"


def test_rosters_and_my_team():
    p = build_profile(fx.LEAGUE, "{abcd-1234}")
    assert p.my_team_id == "1" and p.platform_user_id is None
    mine = p.my_team()
    names = [p.players[x].name if x != "0" else None for x in mine.starters]
    assert names == ["Patrick Mahomes", "Bijan Robinson", None, "Justin Jefferson", None,
                     "Trey McBride", "Garrett Wilson", None, "Chiefs D/ST"]
    assert [p.players[x].name for x in mine.bench] == ["Tyler Allgeier"]
    assert p.players[mine.reserve[0]].injury_status == "IR"
    assert p.players["4262921"].injury_status == "Questionable"
    assert p.players["4262921"].nfl_team == "MIN" and p.players["-16012"].position == "DEF"
    assert mine.record.points_for == 1600.42
    assert p.teams[1].name == "Sam's Squad"
    assert build_profile(fx.LEAGUE).my_team_id is None


def test_parse_league_id():
    assert parse_league_id(" 555 ") == "555"
    assert parse_league_id("https://fantasy.espn.com/football/league?leagueId=555&seasonId=2026") == "555"
    with pytest.raises(EspnError):
        parse_league_id("my league")


def test_default_season():
    assert default_season(date(2026, 12, 20)) == "2026"
    assert default_season(date(2027, 1, 10)) == "2026"


def test_import_private_league(client):
    with respx.mock(assert_all_called=False) as m:
        def handler(request):
            cookie = request.headers.get("cookie", "")
            if "espn_s2=SECRETS2VALUE" in cookie and "SWID={ABCD-1234}" in cookie:
                return Response(200, json=fx.LEAGUE)
            return Response(401, json={"messages": ["not authorized"]})
        m.get(url__startswith=ESPN).mock(side_effect=handler)
        m.route(host="testserver").pass_through()

        r = client.post("/api/espn/import", json={"league": "555"})
        assert r.status_code == 401 and "private" in r.json()["detail"]

        r = client.post("/api/espn/import", json={"league": "leagueId=555", "espn_s2": "SECRETS2VALUE", "swid": "abcd-1234"})
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["profile"]["my_team_id"] == "1"
        assert "SECRETS2VALUE" not in r.text and "ABCD" not in r.text  # cookies never go back to the browser

        r = client.post("/api/profiles/espn:555/refresh")  # uses the saved cookies
        assert r.status_code == 200, r.text
        assert client.delete("/api/profiles/espn:555").status_code == 200
