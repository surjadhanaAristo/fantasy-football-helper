"""Score a stat line with a league's own scoring rules."""

from app.models import LeagueSettings


def rules_for(settings: LeagueSettings, position: str | None = None) -> dict[str, float]:
    """The league's points per stat for one position."""
    overrides = settings.scoring_by_position.get(position or "", {})
    return {**settings.scoring, **overrides} if overrides else settings.scoring


def fantasy_points(stats: dict[str, float], settings: LeagueSettings, position: str | None = None) -> float:
    """Points for one player's stat line (actual or projected).

    Stat keys follow Sleeper's names (pass_yd, pass_td, rush_yd, rec, rec_yd, ...).
    Stats the league doesn't score are ignored.
    """
    rules = rules_for(settings, position)
    return round(sum(float(v) * rules.get(k, 0.0) for k, v in stats.items()
                     if isinstance(v, (int, float))), 2)


def scoring_format(settings: LeagueSettings) -> str:
    """A short label like "PPR", "Half PPR" or "Standard", plus "Superflex" when it applies."""
    ppr = settings.scoring.get("rec", 0.0)
    label = "PPR" if ppr >= 1 else "Half PPR" if ppr >= 0.5 else "Standard" if ppr == 0 else f"{ppr:g} PPR"
    te_rec = settings.scoring_by_position.get("TE", {}).get("rec", ppr)
    if settings.scoring.get("bonus_rec_te") or te_rec > ppr:
        label += " + TE premium"
    if settings.is_superflex:
        label += ", Superflex"
    return label
