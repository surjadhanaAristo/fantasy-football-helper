"""Map each platform's player ids to Sleeper ids, which the projections use."""

import re

from app.models import LeagueProfile

_SUFFIXES = re.compile(r"\b(jr|sr|ii|iii|iv|v)\b")


def normalize_name(name: str) -> str:
    """'Aaron Jones Sr.' and 'aaron jones' both become 'aaronjones'."""
    name = _SUFFIXES.sub("", name.lower().replace(".", ""))
    return re.sub(r"[^a-z]", "", name)


def to_sleeper_ids(profile: LeagueProfile, sleeper_players: dict[str, dict]) -> dict[str, str]:
    if profile.platform == "sleeper":
        return {pid: pid for pid in profile.players}

    # Sleeper lists ESPN ids for many players, but not all, so fall back to name + position,
    # preferring a player on the same NFL team.
    by_espn = {str(p["espn_id"]): sid for sid, p in sleeper_players.items() if p.get("espn_id")}
    by_name: dict[tuple[str, str], list[tuple[str, dict]]] = {}
    for sid, p in sleeper_players.items():
        full = p.get("full_name") or f"{p.get('first_name', '')} {p.get('last_name', '')}"
        by_name.setdefault((normalize_name(full), p.get("position") or ""), []).append((sid, p))

    out = {}
    for pid, player in profile.players.items():
        if player.position == "DEF" and player.nfl_team:
            out[pid] = player.nfl_team  # Sleeper ids defenses by team abbreviation
        elif pid in by_espn:
            out[pid] = by_espn[pid]
        else:
            matches = by_name.get((normalize_name(player.name), player.position or ""), [])
            matches.sort(key=lambda m: (m[1].get("team") != player.nfl_team, not m[1].get("active")))
            if matches:
                out[pid] = matches[0][0]
    return out
