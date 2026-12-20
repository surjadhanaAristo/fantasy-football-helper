"""ESPN importer.

ESPN's fantasy API is unofficial. Public leagues can be read with just the league id.
Private leagues also need the espn_s2 and SWID cookies from a signed-in browser;
those are stored only in the local database, never returned to the browser.
"""

import re
from collections import defaultdict
from datetime import date, datetime, timezone

import httpx

from app import config
from app.models import LeagueProfile, LeagueSettings, Player, Record, Team
from app.platforms import espn_constants as C

VIEWS = ("mTeam", "mRoster", "mSettings")


class EspnError(Exception):
    """A user-facing problem, such as a missing league or a private league without cookies."""


class EspnAuthError(EspnError):
    pass


def default_season(today: date | None = None) -> str:
    """NFL seasons run September to early February, so January games belong to last year."""
    today = today or date.today()
    return str(today.year if today.month >= 3 else today.year - 1)


def parse_league_id(text: str) -> str:
    """Accept a bare id or a pasted league URL such as ...?leagueId=12345&teamId=3."""
    text = text.strip()
    m = re.search(r"leagueId=(\d+)", text)
    if m:
        return m.group(1)
    if text.isdigit():
        return text
    raise EspnError("That doesn't look like an ESPN league id. Paste the league's URL or the number after leagueId=.")


def normalize_swid(swid: str | None) -> str | None:
    if not swid:
        return None
    swid = swid.strip().strip("{}")
    return "{" + swid.upper() + "}"


class EspnClient:
    def __init__(self, client: httpx.AsyncClient | None = None, base_url: str | None = None):
        self._client = client or httpx.AsyncClient(timeout=30)
        self._base = (base_url or config.ESPN_BASE_URL).rstrip("/")

    async def fetch_league(self, league_id: str, season: str, espn_s2: str | None = None,
                           swid: str | None = None, views: tuple[str, ...] = VIEWS,
                           scoring_period: int | None = None) -> dict:
        headers = {"Accept": "application/json"}
        cookies = bool(espn_s2 and swid)
        if cookies:
            headers["Cookie"] = f"espn_s2={espn_s2.strip()}; SWID={normalize_swid(swid)}"
        url = f"{self._base}/seasons/{season}/segments/0/leagues/{league_id}"
        params = [("view", v) for v in views]
        if scoring_period:
            params.append(("scoringPeriodId", str(scoring_period)))
        resp = await self._client.get(url, params=params, headers=headers)
        if resp.status_code in (401, 403):
            raise EspnAuthError(
                "This ESPN league is private. Add your espn_s2 and SWID cookies to import it."
                if not cookies else "ESPN rejected those cookies. They may have expired; copy them again.")
        if resp.status_code == 404:
            hint = "" if cookies else " If it's a private league, add your cookies and try again."
            raise EspnError(f"ESPN couldn't find league {league_id} for the {season} season.{hint}")
        resp.raise_for_status()
        if "json" not in resp.headers.get("content-type", ""):
            # ESPN sometimes answers a private league with an HTML login page instead of a 401.
            raise EspnAuthError("ESPN didn't return league data. If the league is private, add your cookies.")
        data = resp.json()
        return data[0] if isinstance(data, list) else data

    async def matchup(self, league_id: str, season: str, week: int, team_id: str,
                      espn_s2: str | None = None, swid: str | None = None) -> dict | None:
        """This week's game for one team: {"opponent_id", "points", "opponent_points"}."""
        data = await self.fetch_league(league_id, season, espn_s2, swid,
                                       views=("mMatchupScore", "mSettings"), scoring_period=week)
        periods = ((data.get("settings") or {}).get("scheduleSettings") or {}).get("matchupPeriods") or {}
        period = next((int(mp) for mp, weeks in periods.items() if week in weeks), week)
        for game in data.get("schedule") or []:
            if game.get("matchupPeriodId") != period:
                continue
            home, away = game.get("home") or {}, game.get("away") or {}
            for me, opp in ((home, away), (away, home)):
                if str(me.get("teamId")) == team_id:
                    if not opp:
                        return None  # a bye week in the playoffs
                    pts = lambda side: float(side.get("totalPointsLive") or side.get("totalPoints") or 0)
                    return {"opponent_id": str(opp.get("teamId")), "points": pts(me), "opponent_points": pts(opp)}
        return None

    async def import_league(self, league_id: str, season: str | None = None, espn_s2: str | None = None,
                            swid: str | None = None) -> LeagueProfile:
        season = season or default_season()
        data = await self.fetch_league(league_id, season, espn_s2, swid)
        return build_profile(data, swid)


def _scoring(items: list[dict]) -> tuple[dict[str, float], dict[str, dict[str, float]]]:
    """League-wide points per stat, plus position-specific overrides (ESPN often scores
    D/ST stats only through an override for the D/ST slot)."""
    scoring: dict[str, float] = defaultdict(float)
    by_pos: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for item in items:
        sid, pts = item.get("statId"), float(item.get("points") or 0)
        name, per = C.SCORING_STATS.get(sid, (f"espn_{sid}", 1))
        scoring[name] += pts / per
        for slot, value in (item.get("pointsOverrides") or {}).items():
            pos = C.LINEUP_SLOTS.get(int(slot))
            if pos:
                by_pos[pos][name] += float(value) / per
    flat = {k: round(v, 4) for k, v in scoring.items() if v}
    overrides = {pos: {k: round(v, 4) for k, v in rules.items() if round(v, 4) != flat.get(k, 0)}
                 for pos, rules in by_pos.items()}
    return flat, {pos: rules for pos, rules in overrides.items() if rules}


def _slots(counts: dict[str, int]) -> tuple[list[str], int, int]:
    starting, bench, ir = [], 0, 0
    for sid, n in counts.items():
        sid, n = int(sid), int(n or 0)
        if not n:
            continue
        if sid == C.BENCH_SLOT:
            bench += n
        elif sid == C.IR_SLOT:
            ir += n
        elif sid in C.LINEUP_SLOTS:
            starting += [C.LINEUP_SLOTS[sid]] * n
    order = {s: i for i, s in enumerate(C.SLOT_ORDER)}
    starting.sort(key=lambda s: order.get(s, len(order)))
    return starting, bench, ir


def _player(entry: dict) -> Player:
    p = (entry.get("playerPoolEntry") or {}).get("player") or {}
    pid = str(entry.get("playerId") or p.get("id"))
    status = p.get("injuryStatus") or entry.get("injuryStatus")
    return Player(
        id=pid,
        name=p.get("fullName") or pid,
        position=C.POSITIONS.get(p.get("defaultPositionId")),
        nfl_team=C.PRO_TEAMS.get(p.get("proTeamId")),
        injury_status=C.INJURY_STATUS.get(status) if status else None,
    )


def _team_name(t: dict) -> str:
    name = (t.get("name") or f"{t.get('location', '')} {t.get('nickname', '')}").strip()
    return name or t.get("abbrev") or f"Team {t['id']}"


def build_profile(data: dict, swid: str | None = None) -> LeagueProfile:
    """Convert ESPN's league response into a LeagueProfile. Pure, so it is easy to test."""
    swid = normalize_swid(swid)
    settings = data.get("settings") or {}
    roster_slots, bench_slots, ir_slots = _slots((settings.get("rosterSettings") or {}).get("lineupSlotCounts") or {})
    members = {m["id"]: m for m in data.get("members") or []}
    regular_season_weeks = (settings.get("scheduleSettings") or {}).get("matchupPeriodCount")

    teams, players, my_team_id = [], {}, None
    for t in data.get("teams") or []:
        by_slot: dict[str, list[str]] = defaultdict(list)
        bench, reserve = [], []
        for entry in (t.get("roster") or {}).get("entries") or []:
            pl = _player(entry)
            players[pl.id] = pl
            slot = entry.get("lineupSlotId")
            if slot == C.BENCH_SLOT:
                bench.append(pl.id)
            elif slot == C.IR_SLOT:
                reserve.append(pl.id)
            else:
                by_slot[C.LINEUP_SLOTS.get(slot, "BN")].append(pl.id)
        starters = [by_slot[s].pop(0) if by_slot[s] else "0" for s in roster_slots]
        bench = [pid for rest in by_slot.values() for pid in rest] + bench  # anything left over

        owners = t.get("owners") or []
        owner = members.get(owners[0], {}) if owners else {}
        overall = (t.get("record") or {}).get("overall") or {}
        team = Team(
            team_id=str(t["id"]),
            name=_team_name(t),
            owner_id=None,  # ESPN owner ids are SWIDs, which double as login cookies
            owner_name=owner.get("displayName"),
            record=Record(
                wins=int(overall.get("wins") or 0),
                losses=int(overall.get("losses") or 0),
                ties=int(overall.get("ties") or 0),
                points_for=round(float(overall.get("pointsFor") or 0), 2),
                points_against=round(float(overall.get("pointsAgainst") or 0), 2),
            ),
            starters=starters,
            bench=bench,
            reserve=reserve,
        )
        teams.append(team)
        if swid and swid in {normalize_swid(o) for o in owners}:
            my_team_id = team.team_id

    league_id = str(data.get("id"))
    scoring, scoring_by_position = _scoring((settings.get("scoringSettings") or {}).get("scoringItems") or [])
    return LeagueProfile(
        id=f"espn:{league_id}",
        platform="espn",
        league_id=league_id,
        season=str(data.get("seasonId")),
        name=settings.get("name") or f"ESPN league {league_id}",
        settings=LeagueSettings(
            roster_slots=roster_slots,
            bench_slots=bench_slots,
            reserve_slots=ir_slots,
            scoring=scoring,
            scoring_by_position=scoring_by_position,
            num_teams=int(settings.get("size") or len(teams)),
            playoff_week_start=regular_season_weeks + 1 if regular_season_weeks else None,
            is_superflex="SUPER_FLEX" in roster_slots or roster_slots.count("QB") > 1,
        ),
        my_team_id=my_team_id,
        platform_user_id=None,  # the SWID is a login cookie, so it stays out of the profile
        teams=teams,
        players=players,
        imported_at=datetime.now(timezone.utc),
    )
