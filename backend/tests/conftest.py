import pytest
import respx
from httpx import Response

from tests.fixtures import sleeper as fx

BASE = "https://api.sleeper.app/v1"


@pytest.fixture
def sleeper_api():
    with respx.mock(base_url=BASE, assert_all_called=False) as m:
        m.get("/state/nfl").mock(return_value=Response(200, json=fx.STATE))
        m.get("/user/ari").mock(return_value=Response(200, json=fx.USER))
        m.get("/user/nobody").mock(return_value=Response(200, content=b"null"))
        m.get("/user/u1/leagues/nfl/2026").mock(return_value=Response(200, json=fx.USER_LEAGUES))
        m.get("/league/L100").mock(return_value=Response(200, json=fx.LEAGUE))
        m.get("/league/L100/rosters").mock(return_value=Response(200, json=fx.ROSTERS))
        m.get("/league/L100/users").mock(return_value=Response(200, json=fx.LEAGUE_USERS))
        m.get("/players/nfl").mock(return_value=Response(200, json=fx.PLAYERS))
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
