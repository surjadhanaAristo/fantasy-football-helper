"""Sleeper importer.

Sleeper's API is public and read-only, so no login is needed: a username is enough
to find every league a person is in. Docs: https://docs.sleeper.com/
"""

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

from app import config
from app.models import LeagueProfile, LeagueSettings, LeagueSummary, Player, Record, Team

NON_STARTING_SLOTS = {"BN", "IR", "TAXI"}
_POSITIONS = "&".join(f"position[]={p}" for p in ("QB", "RB", "WR", "TE", "K", "DEF"))
EMPTY_SLOT = "0"


class SleeperError(Exception):
    """A user-facing problem, such as an unknown username."""


class SleeperClient:
    def __init__(self, client: httpx.AsyncClient | None = None, base_url: str | None = None,
                 cache_dir: Path | None = None):
        self._client = client or httpx.AsyncClient(timeout=30)
        self._base = (base_url or config.SLEEPER_BASE_URL).rstrip("/")
        self._cache_dir = cache_dir or config.DATA_DIR
        self._cache: dict[tuple, tuple[float, object]] = {}

    async def _get(self, path: str) -> Any:
        resp = await self._client.get(f"{self._base}{path}")
        resp.raise_for_status()
        # Sleeper answers "null" (or nothing) for unknown users and leagues.
        return resp.json() if resp.content.strip() else None

    async def current_season(self) -> str:
        state = await self._get("/state/nfl")
        return str(state.get("league_season") or state["season"])

    async def current_week(self) -> int:
        state = await self._get("/state/nfl")
        return int(state.get("display_week") or state.get("week") or 1)

    async def _cached(self, key: tuple, max_age: float, path: str):
        hit = self._cache.get(key)
        if hit and time.time() - hit[0] < max_age:
            return hit[1]
        # These endpoints live beside /v1 rather than under it.
        resp = await self._client.get(self._base.removesuffix("/v1") + path)
        resp.raise_for_status()
        data = resp.json() or []
        self._cache[key] = (time.time(), data)
        return data

    async def projections(self, season: str, week: int) -> dict[str, dict]:
        """Weekly projections by Sleeper player id, cached for 20 minutes.

        Sleeper serves these (from Rotowire) on an undocumented endpoint. Each entry has
        "stats" keyed by Sleeper stat names, plus "team" and "opponent".
        """
        rows = await self._cached(("proj", season, week), 20 * 60,
                                  f"/projections/nfl/{season}/{week}?season_type=regular&{_POSITIONS}")
        return {str(r["player_id"]): r for r in rows if r.get("player_id")}

    async def stats(self, season: str, week: int) -> dict[str, dict]:
        """This week's real stats so far, by Sleeper player id. Cached for 2 minutes."""
        rows = await self._cached(("stats", season, week), 120,
                                  f"/stats/nfl/{season}/{week}?season_type=regular&{_POSITIONS}")
        return {str(r["player_id"]): r for r in rows if r.get("player_id")}

    async def game_status(self, season: str, week: int) -> dict[str, str]:
        """NFL team -> "pre_game", "in_game" or "complete" for this week. Cached for 2 minutes."""
        games = await self._cached(("schedule", season), 120, f"/schedule/nfl/regular/{season}")
        out = {}
        for g in games:
            if g.get("week") == week:
                for side in ("home", "away"):
                    out[g[side]] = g.get("status") or "pre_game"
        return out

    async def matchups(self, league_id: str, week: int) -> list[dict]:
        return await self._get(f"/league/{league_id}/matchups/{week}") or []

    async def get_user(self, username: str) -> dict:
        user = await self._get(f"/user/{username.strip()}")
        if not user:
            raise SleeperError(f"No Sleeper user named '{username}'.")
        return user

    async def find_leagues(self, username: str, season: str | None = None) -> tuple[dict, list[LeagueSummary]]:
        user = await self.get_user(username)
        season = season or await self.current_season()
        leagues = await self._get(f"/user/{user['user_id']}/leagues/nfl/{season}") or []
        return user, [
            LeagueSummary(
                id=f"sleeper:{lg['league_id']}",
                platform="sleeper",
                league_id=lg["league_id"],
                season=str(lg["season"]),
                name=lg.get("name") or "Unnamed league",
                num_teams=int(lg.get("total_rosters") or 0),
            )
            for lg in leagues
        ]

    async def players(self) -> dict[str, dict]:
        """The full NFL player list (about 5 MB), cached on disk for a day."""
        cache = self._cache_dir / "sleeper_players.json"
        if cache.exists() and time.time() - cache.stat().st_mtime < config.PLAYERS_CACHE_SECONDS:
            return json.loads(cache.read_text())
        data = await self._get("/players/nfl")
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(data))
        return data

    async def import_league(self, league_id: str, user_id: str | None = None) -> LeagueProfile:
        league = await self._get(f"/league/{league_id}")
        if not league:
            raise SleeperError(f"No Sleeper league with id {league_id}.")
        rosters = await self._get(f"/league/{league_id}/rosters") or []
        users = await self._get(f"/league/{league_id}/users") or []
        all_players = await self.players()
        return build_profile(league, rosters, users, all_players, user_id)


def _points(settings: dict, key: str) -> float:
    return float(settings.get(key) or 0) + float(settings.get(f"{key}_decimal") or 0) / 100


def _player(pid: str, raw: dict | None) -> Player:
    raw = raw or {}
    if raw.get("position") == "DEF":
        name = f"{raw.get('first_name', pid)} {raw.get('last_name', '')}".strip()
    else:
        name = raw.get("full_name") or f"{raw.get('first_name', '')} {raw.get('last_name', '')}".strip() or pid
    return Player(
        id=pid,
        name=name,
        position=raw.get("position"),
        nfl_team=raw.get("team"),
        injury_status=raw.get("injury_status"),
    )


def build_profile(league: dict, rosters: list[dict], users: list[dict],
                  all_players: dict[str, dict], user_id: str | None = None) -> LeagueProfile:
    """Convert raw Sleeper responses into a LeagueProfile. Pure, so it is easy to test."""
    slots = league.get("roster_positions") or []
    lg_settings = league.get("settings") or {}
    users_by_id = {u["user_id"]: u for u in users}

    teams: list[Team] = []
    player_ids: set[str] = set()
    my_team_id = None
    for r in rosters:
        owner = users_by_id.get(r.get("owner_id") or "", {})
        team_name = ((owner.get("metadata") or {}).get("team_name") or "").strip() \
            or owner.get("display_name") or f"Team {r['roster_id']}"
        starters = [p for p in (r.get("starters") or [])]
        reserve = list(r.get("reserve") or []) + list(r.get("taxi") or [])
        active_starters = {p for p in starters if p != EMPTY_SLOT}
        bench = [p for p in (r.get("players") or []) if p not in active_starters and p not in reserve]
        s = r.get("settings") or {}
        team = Team(
            team_id=str(r["roster_id"]),
            name=team_name,
            owner_id=r.get("owner_id"),
            owner_name=owner.get("display_name"),
            record=Record(
                wins=int(s.get("wins") or 0),
                losses=int(s.get("losses") or 0),
                ties=int(s.get("ties") or 0),
                points_for=_points(s, "fpts"),
                points_against=_points(s, "fpts_against"),
            ),
            starters=starters,
            bench=bench,
            reserve=reserve,
        )
        teams.append(team)
        player_ids.update(p for p in starters + bench + reserve if p != EMPTY_SLOT)
        if user_id and (r.get("owner_id") == user_id or user_id in (r.get("co_owners") or [])):
            my_team_id = team.team_id

    starting = [s for s in slots if s not in NON_STARTING_SLOTS]
    return LeagueProfile(
        id=f"sleeper:{league['league_id']}",
        platform="sleeper",
        league_id=league["league_id"],
        season=str(league.get("season")),
        name=league.get("name") or "Unnamed league",
        settings=LeagueSettings(
            roster_slots=starting,
            bench_slots=slots.count("BN"),
            reserve_slots=int(lg_settings.get("reserve_slots") or slots.count("IR")),
            scoring={k: float(v) for k, v in (league.get("scoring_settings") or {}).items()},
            num_teams=int(league.get("total_rosters") or len(rosters)),
            playoff_week_start=lg_settings.get("playoff_week_start"),
            is_superflex="SUPER_FLEX" in starting or starting.count("QB") > 1,
        ),
        my_team_id=my_team_id,
        platform_user_id=user_id,
        teams=teams,
        players={pid: _player(pid, all_players.get(pid)) for pid in sorted(player_ids)},
        imported_at=datetime.now(timezone.utc),
    )
