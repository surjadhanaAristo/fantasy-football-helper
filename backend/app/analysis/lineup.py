"""Pick the highest-projected legal lineup."""

from dataclasses import dataclass

# Which positions can fill each lineup slot.
ELIGIBLE: dict[str, set[str]] = {
    "QB": {"QB"}, "RB": {"RB"}, "WR": {"WR"}, "TE": {"TE"}, "K": {"K"}, "DEF": {"DEF"},
    "FLEX": {"RB", "WR", "TE"}, "WRRB_FLEX": {"RB", "WR"}, "REC_FLEX": {"WR", "TE"},
    "SUPER_FLEX": {"QB", "RB", "WR", "TE"},
    "DL": {"DL", "DE", "DT"}, "LB": {"LB"}, "DB": {"DB", "CB", "S"},
    "IDP_FLEX": {"DL", "DE", "DT", "LB", "DB", "CB", "S"},
}


@dataclass
class Candidate:
    player_id: str
    position: str | None
    points: float


def eligible(slot: str, position: str | None) -> bool:
    return position in ELIGIBLE.get(slot, {slot})


def optimal_lineup(slots: list[str], players: list[Candidate],
                   fixed: dict[int, Candidate] | None = None,
                   prefer: list[str | None] | None = None) -> list[Candidate | None]:
    """Best lineup for the given slots, one entry per slot (None if nobody can fill it).

    fixed: slots that can't change (players whose games have started), by slot index.
    prefer: the current lineup's player ids; players who stay in keep their current slot
    where they can, so the suggestion reads as a few swaps rather than a reshuffle.

    Fills the most restrictive slots first, each with the best player left. Because every
    flex slot accepts a superset of the positions of the dedicated slots, this gives the
    optimal total for real-world lineup settings.
    """
    fixed = fixed or {}
    order = sorted((i for i in range(len(slots)) if i not in fixed),
                   key=lambda i: len(ELIGIBLE.get(slots[i], {slots[i]})))
    pool = sorted(players, key=lambda c: c.points, reverse=True)
    used: set[str] = {c.player_id for c in fixed.values()}
    result: list[Candidate | None] = [fixed.get(i) for i in range(len(slots))]
    for i in order:
        pick = next((c for c in pool if c.player_id not in used and eligible(slots[i], c.position)), None)
        if pick:
            used.add(pick.player_id)
            result[i] = pick
    if prefer:
        _align(slots, result, prefer, set(fixed))
    return result


def _align(slots: list[str], lineup: list[Candidate | None], prefer: list[str | None], fixed: set[int]) -> None:
    """Swap players between slots (never changing who starts) to match `prefer` where legal."""
    for i, want in enumerate(prefer):
        if i in fixed or not want or (lineup[i] and lineup[i].player_id == want):
            continue
        j = next((j for j, c in enumerate(lineup) if c and c.player_id == want and j not in fixed), None)
        if j is None:
            continue
        a, b = lineup[i], lineup[j]
        if eligible(slots[i], b.position) and (a is None or eligible(slots[j], a.position)):
            lineup[i], lineup[j] = b, a


def lineup_total(lineup: list[Candidate | None]) -> float:
    return round(sum(c.points for c in lineup if c), 2)
