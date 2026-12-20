"""Platform-neutral data model.

Every importer (Sleeper now, ESPN next) converts its platform's data into these
shapes, so the analysis code never needs to know where a league came from.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

Platform = Literal["sleeper", "espn"]


class Player(BaseModel):
    id: str
    name: str
    position: str | None = None
    nfl_team: str | None = None
    injury_status: str | None = None
    bye_week: int | None = None


class Record(BaseModel):
    wins: int = 0
    losses: int = 0
    ties: int = 0
    points_for: float = 0.0
    points_against: float = 0.0


class Team(BaseModel):
    team_id: str
    name: str
    owner_id: str | None = None
    owner_name: str | None = None
    record: Record = Field(default_factory=Record)
    starters: list[str] = Field(default_factory=list)
    """Player ids in the order of the league's starting roster slots."""
    bench: list[str] = Field(default_factory=list)
    reserve: list[str] = Field(default_factory=list)
    """Injured reserve and other non-active slots."""


class LeagueSettings(BaseModel):
    roster_slots: list[str]
    """Starting slots in order, such as ["QB", "RB", "RB", "WR", "FLEX", ...]. Bench and IR are left out."""
    bench_slots: int = 0
    reserve_slots: int = 0
    scoring: dict[str, float]
    """Points per stat, keyed by Sleeper's stat names (pass_td, rec, rush_yd, ...)."""
    scoring_by_position: dict[str, dict[str, float]] = Field(default_factory=dict)
    """Position-specific values that replace the ones above, like ESPN's D/ST-only rules."""
    num_teams: int
    playoff_week_start: int | None = None
    is_superflex: bool = False


class LeagueProfile(BaseModel):
    id: str
    """Our own id: "<platform>:<league id>"."""
    platform: Platform
    league_id: str
    season: str
    name: str
    settings: LeagueSettings
    my_team_id: str | None = None
    platform_user_id: str | None = None
    """Your account id on the platform, kept so a refresh can find your team again."""
    teams: list[Team]
    players: dict[str, Player]
    """Every player on any roster in the league, by id."""
    imported_at: datetime

    def my_team(self) -> Team | None:
        return next((t for t in self.teams if t.team_id == self.my_team_id), None)


class LeagueSummary(BaseModel):
    id: str
    platform: Platform
    league_id: str
    season: str
    name: str
    num_teams: int
    my_team_name: str | None = None
    imported_at: datetime | None = None
    """None when the league has been found but not imported yet."""
