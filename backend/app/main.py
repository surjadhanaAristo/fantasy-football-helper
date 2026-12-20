"""HTTP API for the web app. Run with: uvicorn app.main:app --reload"""

from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app import config
from app.analysis.scoring import scoring_format
from app.analysis.week import WeekData, WeekReport, build_week_report
from app.platforms.idmap import to_sleeper_ids
from app.models import LeagueProfile, LeagueSummary
from app.platforms.espn import EspnAuthError, EspnClient, EspnError, parse_league_id
from app.platforms.sleeper import SleeperClient, SleeperError
from app.store import ProfileStore, summarize

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with httpx.AsyncClient(timeout=30) as http:
        app.state.sleeper = SleeperClient(http)
        app.state.espn = EspnClient(http)
        app.state.store = ProfileStore()
        yield


app = FastAPI(title="Fantasy Football Helper", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"])


def sleeper() -> SleeperClient:
    return app.state.sleeper


def espn() -> EspnClient:
    return app.state.espn


def store() -> ProfileStore:
    return app.state.store


class SleeperLookup(BaseModel):
    username: str
    season: str | None = None


class SleeperLookupResult(BaseModel):
    user_id: str
    display_name: str
    season: str
    leagues: list[LeagueSummary]


class SleeperImport(BaseModel):
    league_id: str
    user_id: str | None = None


class ProfileView(BaseModel):
    profile: LeagueProfile
    scoring_format: str


def _view(p: LeagueProfile) -> ProfileView:
    return ProfileView(profile=p, scoring_format=scoring_format(p.settings))


async def _guard(coro, platform: str = "Sleeper"):
    try:
        return await coro
    except EspnAuthError as e:
        raise HTTPException(401, str(e))
    except (SleeperError, EspnError) as e:
        raise HTTPException(404, str(e))
    except httpx.HTTPError as e:
        raise HTTPException(502, f"Couldn't reach {platform}: {e}")


@app.get("/api/health")
def health():
    return {"ok": True}


@app.post("/api/sleeper/leagues", response_model=SleeperLookupResult)
async def sleeper_leagues(body: SleeperLookup, client: SleeperClient = Depends(sleeper),
                          db: ProfileStore = Depends(store)):
    user, leagues = await _guard(client.find_leagues(body.username, body.season))
    saved = {s.id: s for s in db.summaries()}
    leagues = [saved.get(lg.id, lg) for lg in leagues]
    season = body.season or (leagues[0].season if leagues else await _guard(client.current_season()))
    return SleeperLookupResult(user_id=user["user_id"], display_name=user.get("display_name") or body.username,
                               season=season, leagues=leagues)


@app.post("/api/sleeper/import", response_model=ProfileView)
async def sleeper_import(body: SleeperImport, client: SleeperClient = Depends(sleeper),
                         db: ProfileStore = Depends(store)):
    profile = await _guard(client.import_league(body.league_id, body.user_id))
    db.save(profile)
    return _view(profile)


class EspnImport(BaseModel):
    league: str
    """The league id, or the league's URL from the browser."""
    season: str | None = None
    espn_s2: str | None = None
    swid: str | None = None


@app.post("/api/espn/import", response_model=ProfileView)
async def espn_import(body: EspnImport, client: EspnClient = Depends(espn), db: ProfileStore = Depends(store)):
    try:
        league_id = parse_league_id(body.league)
    except EspnError as e:
        raise HTTPException(400, str(e))
    creds = {"espn_s2": body.espn_s2.strip(), "swid": body.swid.strip()} if body.espn_s2 and body.swid else {}
    profile = await _guard(client.import_league(league_id, body.season, **creds), "ESPN")
    old = db.get(profile.id)
    if old and not profile.my_team_id:
        profile.my_team_id = old.my_team_id
    db.save(profile)
    if creds:
        db.save_credentials(profile.id, creds)
    return _view(profile)


@app.get("/api/profiles", response_model=list[LeagueSummary])
def list_profiles(db: ProfileStore = Depends(store)):
    return db.summaries()


@app.get("/api/profiles/{profile_id}", response_model=ProfileView)
def get_profile(profile_id: str, db: ProfileStore = Depends(store)):
    p = db.get(profile_id)
    if not p:
        raise HTTPException(404, "League not found.")
    return _view(p)


async def _reimport(old: LeagueProfile, db: ProfileStore) -> LeagueProfile:
    if old.platform == "espn":
        new = await _guard(espn().import_league(old.league_id, old.season,
                                                **db.get_credentials(old.id)), "ESPN")
    else:
        new = await _guard(sleeper().import_league(old.league_id, old.platform_user_id))
    if not new.my_team_id:
        new.my_team_id = old.my_team_id  # keep a team picked by hand
    db.save(new)
    return new


@app.post("/api/profiles/{profile_id}/refresh", response_model=ProfileView)
async def refresh_profile(profile_id: str, db: ProfileStore = Depends(store)):
    old = db.get(profile_id)
    if not old:
        raise HTTPException(404, "League not found.")
    return _view(await _reimport(old, db))


async def _matchup(p: LeagueProfile, week: int, db: ProfileStore) -> dict | None:
    """This week's opponent and live scores. Best effort: the report still works without it."""
    try:
        if p.platform == "espn":
            return await espn().matchup(p.league_id, p.season, week, p.my_team_id, **db.get_credentials(p.id))
        games = await sleeper().matchups(p.league_id, week)
        mine = next((g for g in games if str(g.get("roster_id")) == p.my_team_id), None)
        if not mine or mine.get("matchup_id") is None:
            return None
        opp = next((g for g in games if g.get("matchup_id") == mine["matchup_id"] and g is not mine), None)
        if not opp:
            return None
        pts = lambda g: float(g.get("custom_points") or g.get("points") or 0)
        return {"opponent_id": str(opp["roster_id"]), "points": pts(mine), "opponent_points": pts(opp)}
    except (HTTPException, httpx.HTTPError, EspnError, SleeperError):
        return None


async def _week_report(p: LeagueProfile, week: int | None, db: ProfileStore) -> WeekReport:
    if datetime.now(timezone.utc) - p.imported_at > timedelta(minutes=10):
        p = await _reimport(p, db)  # lineups and injuries change through the week
    if not p.my_team_id:
        raise HTTPException(400, "Pick your team in this league first.")
    sc = sleeper()
    week = week or await _guard(sc.current_week())
    data = WeekData(
        week=week,
        projections=await _guard(sc.projections(p.season, week)),
        to_sleeper_id=to_sleeper_ids(p, await _guard(sc.players()) if p.platform != "sleeper" else {}),
        actual_stats=await _guard(sc.stats(p.season, week)),
        game_status=await _guard(sc.game_status(p.season, week)),
        matchup=await _matchup(p, week, db),
    )
    return build_week_report(p, data)


@app.get("/api/profiles/{profile_id}/week", response_model=WeekReport)
async def week_report(profile_id: str, week: int | None = None, db: ProfileStore = Depends(store)):
    p = db.get(profile_id)
    if not p:
        raise HTTPException(404, "League not found.")
    return await _week_report(p, week, db)


class DashboardItem(BaseModel):
    league: LeagueSummary
    report: WeekReport | None = None
    error: str | None = None


@app.get("/api/dashboard", response_model=list[DashboardItem])
async def dashboard(db: ProfileStore = Depends(store)):
    """This week's report for every league, so the home screen can show them all at once."""
    items = []
    for p in db.all():
        try:
            items.append(DashboardItem(league=summarize(p), report=await _week_report(p, None, db)))
        except HTTPException as e:
            items.append(DashboardItem(league=summarize(p), error=str(e.detail)))
    return items


class MyTeam(BaseModel):
    team_id: str


@app.put("/api/profiles/{profile_id}/my-team", response_model=LeagueSummary)
def set_my_team(profile_id: str, body: MyTeam, db: ProfileStore = Depends(store)):
    p = db.get(profile_id)
    if not p:
        raise HTTPException(404, "League not found.")
    if body.team_id not in {t.team_id for t in p.teams}:
        raise HTTPException(400, "That team isn't in this league.")
    p.my_team_id = body.team_id
    db.save(p)
    return summarize(p)


@app.delete("/api/profiles/{profile_id}")
def delete_profile(profile_id: str, db: ProfileStore = Depends(store)):
    if not db.delete(profile_id):
        raise HTTPException(404, "League not found.")
    return {"deleted": profile_id}


# Serve the built front end from the same server, so one process runs the whole app.
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        file = FRONTEND_DIST / path
        return FileResponse(file if path and file.is_file() else FRONTEND_DIST / "index.html")
