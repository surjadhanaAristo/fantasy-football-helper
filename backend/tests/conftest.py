import pytest
import respx
from httpx import Response

from tests.fixtures import sleeper as fx

BASE = "https://api.sleeper.app/v1"


@pytest.fixture
def sleeper_api():
    with respx.mock(assert_all_called=False) as m:
        m.get(f"{BASE}/state/nfl").mock(return_value=Response(200, json=fx.STATE))
        m.get(f"{BASE}/user/ari").mock(return_value=Response(200, json=fx.USER))
        m.get(f"{BASE}/user/nobody").mock(return_value=Response(200, content=b"null"))
        m.get(f"{BASE}/user/u1/leagues/nfl/2026").mock(return_value=Response(200, json=fx.USER_LEAGUES))
        m.get(f"{BASE}/league/L100").mock(return_value=Response(200, json=fx.LEAGUE))
        m.get(f"{BASE}/league/L100/rosters").mock(return_value=Response(200, json=fx.ROSTERS))
        m.get(f"{BASE}/league/L100/users").mock(return_value=Response(200, json=fx.LEAGUE_USERS))
        m.get(f"{BASE}/players/nfl").mock(return_value=Response(200, json=fx.PLAYERS))
        m.get(f"{BASE}/league/L100/matchups/16").mock(return_value=Response(200, json=fx.MATCHUPS))
        root = "https://api.sleeper.app"
        m.get(url__startswith=f"{root}/projections/nfl/2026/16").mock(return_value=Response(200, json=fx.PROJECTIONS))
        m.get(url__startswith=f"{root}/stats/nfl/2026/16").mock(return_value=Response(200, json=fx.STATS))
        m.get(f"{root}/schedule/nfl/regular/2026").mock(return_value=Response(200, json=fx.SCHEDULE))
        yield m


@pytest.fixture
def client(tmp_path, monkeypatch, sleeper_api):
    from app import config
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.sqlite3")
    from fastapi.testclient import TestClient
    from app.main import app
    with TestClient(app) as c:
        yield c
