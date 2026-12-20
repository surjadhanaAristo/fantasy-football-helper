"""This week's report for one league: best lineup, start/sit calls, waivers and matchup.

Everything here is pure: it takes a league profile plus the week's projections, live
stats and NFL game statuses, and returns numbers. That makes it easy to test and to
experiment with (try changing the injury discounts or the in-game estimate).
"""

import math
from dataclasses import dataclass, field

from pydantic import BaseModel

from app.analysis.lineup import Candidate, eligible, lineup_total, optimal_lineup
from app.analysis.projections import project_points
from app.models import LeagueProfile, Player, Team

# Statuses that mean the player won't play, and how much to trust the rest.
WONT_PLAY = {"Out", "IR", "Sus", "PUP", "NA", "COV"}
INJURY_DISCOUNT = {"Doubtful": 0.25}
GAME_TIME_DECISION = {"Questionable", "Doubtful"}
# Rough game-to-game spread of a player's score, as a share of the projection.
POINTS_SPREAD = 0.45
# With no game clock, assume a game in progress is about half done.
IN_GAME_REMAINING = 0.5


@dataclass
class WeekData:
    """Everything outside the league itself that the report needs."""
    week: int
    projections: dict[str, dict]
    """Sleeper player id -> projection row ("stats", "team", "opponent", "player")."""
    to_sleeper_id: dict[str, str]
    """This league's player ids -> Sleeper ids (identical for Sleeper leagues)."""
    actual_stats: dict[str, dict] = field(default_factory=dict)
    """Sleeper player id -> this week's real stats so far."""
    game_status: dict[str, str] = field(default_factory=dict)
    """NFL team -> "pre_game", "in_game" or "complete"."""
    matchup: dict | None = None
    """{"opponent_id", "points", "opponent_points"} from the fantasy platform, if known."""


class ProjectedPlayer(BaseModel):
    id: str
    name: str
    position: str | None
    nfl_team: str | None
    opponent: str | None = None
    injury_status: str | None = None
    projected: float
    """Pre-game projection with this league's scoring."""
    actual: float | None = None
    """Points scored so far, once the game has started."""
    expected: float
    """Best guess at the final score: the projection before kickoff, the real score when done."""
    game_status: str = "pre_game"
    locked: bool = False
    """The game has started, so this player can't be moved in or out of the lineup."""
    note: str | None = None


class LineupSlot(BaseModel):
    slot: str
    current: ProjectedPlayer | None
    best: ProjectedPlayer | None


class Move(BaseModel):
    start: ProjectedPlayer
    bench: ProjectedPlayer | None
    slot: str
    gain: float


class WaiverPick(BaseModel):
    player: ProjectedPlayer
    gain: float
    """How many projected points it adds to your best lineup this week."""
    replaces: ProjectedPlayer | None


class Matchup(BaseModel):
    opponent_name: str
    my_expected: float
    """Your current lineup's expected final score."""
    my_best_expected: float
    opponent_expected: float
    win_probability: float
    """Estimate with your best lineup, from points already scored plus projections."""
    my_live: float | None = None
    opponent_live: float | None = None
    opponent_lineup: list[ProjectedPlayer | None]


class WeekReport(BaseModel):
    profile_id: str
    season: str
    week: int
    team_name: str
    expected_current: float
    expected_best: float
    lineup: list[LineupSlot]
    moves: list[Move]
    warnings: list[str]
    bench: list[ProjectedPlayer]
    waivers: list[WaiverPick]
    matchup: Matchup | None


def _project(pid: str, base: Player | None, data: WeekData, settings) -> ProjectedPlayer:
    sid = data.to_sleeper_id.get(pid, pid) if base else pid
    row = data.projections.get(sid)
    raw = (row or {}).get("player") or {}
    if base:
        name = base.name
    elif raw.get("position") == "DEF":
        name = f"{raw.get('first_name', pid)} {raw.get('last_name', '')}".strip()
    else:
        name = f"{raw.get('first_name', '')} {raw.get('last_name', '')}".strip() or pid
    position = (base.position if base else None) or raw.get("position")
    nfl_team = (base.nfl_team if base else None) or (row or {}).get("team") or raw.get("team")
    injury = (base.injury_status if base else None) or raw.get("injury_status")
    status = data.game_status.get(nfl_team or "", "pre_game")

    note = None
    if row is None:
        projected, note = 0.0, "No projection (bye week or not playing)"
    else:
        projected = project_points(row.get("stats") or {}, settings, position)
        if injury in WONT_PLAY:
            projected, note = 0.0, f"{injury}, not expected to play"
        elif injury in INJURY_DISCOUNT:
            projected *= INJURY_DISCOUNT[injury]
            note = f"{injury}, projection reduced"

    actual = None
    expected = projected
    if status != "pre_game":
        stats = data.actual_stats.get(sid)
        actual = round(project_points(stats.get("stats") or {}, settings, position), 2) if stats else 0.0
        expected = actual + (projected * IN_GAME_REMAINING if status == "in_game" else 0)
        note = "Game in progress" if status == "in_game" else "Game over"
    return ProjectedPlayer(id=pid, name=name, position=position, nfl_team=nfl_team,
                           opponent=(row or {}).get("opponent"), injury_status=injury,
                           projected=round(projected, 2), actual=actual, expected=round(expected, 2),
                           game_status=status, locked=status != "pre_game", note=note)


def _spread(p: ProjectedPlayer) -> float:
    remaining = {"pre_game": 1.0, "in_game": IN_GAME_REMAINING}.get(p.game_status, 0.0)
    return (POINTS_SPREAD * p.projected * remaining) ** 2


def _win_probability(mine: list[ProjectedPlayer | None], theirs: list[ProjectedPlayer | None]) -> float:
    diff = sum(p.expected for p in mine if p) - sum(p.expected for p in theirs if p)
    var = sum(_spread(p) for p in mine + theirs if p)
    if var == 0:
        return 1.0 if diff > 0 else 0.0 if diff < 0 else 0.5
    return round(0.5 * (1 + math.erf(diff / math.sqrt(2 * var))), 3)


def _cand(p: ProjectedPlayer) -> Candidate:
    return Candidate(p.id, p.position, p.expected)


def build_week_report(profile: LeagueProfile, data: WeekData, waiver_limit: int = 10) -> WeekReport:
    s = profile.settings
    team = profile.my_team()
    if team is None:
        raise ValueError("Pick your team in this league first.")

    def proj(pid: str) -> ProjectedPlayer:
        return _project(pid, profile.players.get(pid), data, s)

    def lineup_of(t: Team) -> list[ProjectedPlayer | None]:
        starters = list(t.starters) + ["0"] * (len(s.roster_slots) - len(t.starters))
        return [proj(pid) if pid and pid != "0" else None for pid in starters[:len(s.roster_slots)]]

    current = lineup_of(team)
    bench_players = [proj(pid) for pid in team.bench]
    roster = {p.id: p for p in current + bench_players if p}

    # Starters whose games have started stay put; benched players whose games started can't come in.
    fixed = {i: _cand(p) for i, p in enumerate(current) if p and p.locked}
    movable = [_cand(p) for p in roster.values() if not p.locked]
    prefer = [p.id if p else None for p in current]
    best = optimal_lineup(s.roster_slots, movable, fixed, prefer)
    best_players = [roster[c.player_id] if c else None for c in best]
    lineup = [LineupSlot(slot=slot, current=current[i], best=best_players[i]) for i, slot in enumerate(s.roster_slots)]

    # Start/sit: each player coming in, paired with the starter they replace.
    best_ids = {p.id for p in best_players if p}
    current_ids = {p.id for p in current if p}
    going_out = [p for p in current if p and p.id not in best_ids]
    moves = []
    for i, p in enumerate(best_players):
        if p and p.id not in current_ids:
            out = current[i] if current[i] in going_out else (going_out[0] if going_out else None)
            if out:
                going_out.remove(out)
            moves.append(Move(start=p, bench=out, slot=s.roster_slots[i],
                              gain=round(p.expected - (out.expected if out else 0), 2)))

    warnings = []
    for slot_name, p in zip(s.roster_slots, current):
        if p is None:
            warnings.append(f"Your {slot_name} slot is empty.")
        elif not p.locked and p.projected == 0 and p.note:
            warnings.append(f"{p.name} is starting, but: {p.note}.")

    # Game-time decisions: for each questionable or doubtful player in the best lineup,
    # name the bench player to swap in if they're ruled out.
    for i, p in enumerate(best_players):
        if p and not p.locked and p.injury_status in GAME_TIME_DECISION:
            backup = max((b for b in roster.values() if b.id not in best_ids and not b.locked
                          and b.expected > 0 and eligible(s.roster_slots[i], b.position)),
                         key=lambda b: b.expected, default=None)
            plan = f"If they're ruled out, start {backup.name} ({backup.expected:.1f})." if backup \
                else "You have no healthy backup for that slot, so check waivers."
            warnings.append(f"{p.name} is {p.injury_status.lower()}. {plan}")

    # Waivers: projected players on no roster in this league whose games haven't started.
    rostered = {data.to_sleeper_id.get(pid, pid) for t in profile.teams for pid in t.starters + t.bench + t.reserve}
    wanted_positions = {pos for slot in s.roster_slots for pos in ("QB", "RB", "WR", "TE", "K", "DEF")
                        if eligible(slot, pos)}
    by_pos: dict[str, list[ProjectedPlayer]] = {}
    for sid, row in data.projections.items():
        pos = (row.get("player") or {}).get("position")
        if sid in rostered or pos not in wanted_positions:
            continue
        fa = _project(sid, None, data, s)
        if not fa.locked and fa.projected > 0:
            by_pos.setdefault(pos, []).append(fa)
    best_total = lineup_total(best)
    picks = []
    for cands in by_pos.values():
        for fa in sorted(cands, key=lambda p: p.projected, reverse=True)[:15]:
            trial = optimal_lineup(s.roster_slots, movable + [_cand(fa)], fixed)
            gain = round(lineup_total(trial) - best_total, 2)
            if gain >= 0.5:
                trial_ids = {c.player_id for c in trial if c}
                replaced = next((p for p in best_players if p and p.id not in trial_ids), None)
                picks.append(WaiverPick(player=fa, gain=gain, replaces=replaced))
    picks.sort(key=lambda w: w.gain, reverse=True)

    report_matchup = None
    if data.matchup and data.matchup.get("opponent_id"):
        opp = next((t for t in profile.teams if t.team_id == data.matchup["opponent_id"]), None)
        if opp:
            opp_lineup = lineup_of(opp)
            report_matchup = Matchup(
                opponent_name=opp.name,
                my_expected=round(sum(p.expected for p in current if p), 2),
                my_best_expected=round(sum(p.expected for p in best_players if p), 2),
                opponent_expected=round(sum(p.expected for p in opp_lineup if p), 2),
                win_probability=_win_probability(best_players, opp_lineup),
                my_live=data.matchup.get("points"),
                opponent_live=data.matchup.get("opponent_points"),
                opponent_lineup=opp_lineup,
            )

    return WeekReport(
        profile_id=profile.id, season=profile.season, week=data.week, team_name=team.name,
        expected_current=round(sum(p.expected for p in current if p), 2),
        expected_best=round(sum(p.expected for p in best_players if p), 2),
        lineup=lineup, moves=moves, warnings=warnings,
        bench=sorted(bench_players, key=lambda p: p.expected, reverse=True),
        waivers=picks[:waiver_limit], matchup=report_matchup,
    )
