"""Turn a raw projection into fantasy points for one league.

Projections come with Sleeper's stat names and Sleeper's bucket boundaries (points
allowed 14-20, field goals 20-29, ...). ESPN leagues bucket some stats differently,
so derive_stats fills in the other platform's versions before scoring.
"""

from app.analysis.scoring import fantasy_points
from app.models import LeagueSettings

# Points-allowed buckets: (stat name, low, high) inclusive. Both platforms' versions.
PTS_ALLOW_BUCKETS = [
    ("pts_allow_0", 0, 0), ("pts_allow_1_6", 1, 6), ("pts_allow_7_13", 7, 13),
    ("pts_allow_14_20", 14, 20), ("pts_allow_21_27", 21, 27), ("pts_allow_28_34", 28, 34),
    ("pts_allow_35p", 35, 999),
    ("pts_allow_14_17", 14, 17), ("pts_allow_18_21", 18, 21), ("pts_allow_22_27", 22, 27),
    ("pts_allow_35_45", 35, 45), ("pts_allow_46p", 46, 999),
]
YDS_ALLOW_BUCKETS = [
    ("yds_allow_0_100", 0, 99), ("yds_allow_0_99", 0, 99), ("yds_allow_100_199", 100, 199),
    ("yds_allow_200_299", 200, 299), ("yds_allow_300_349", 300, 349), ("yds_allow_350_399", 350, 399),
    ("yds_allow_400_449", 400, 449), ("yds_allow_450_499", 450, 499), ("yds_allow_500_549", 500, 549),
    ("yds_allow_550p", 550, 9999),
]


def derive_stats(stats: dict[str, float]) -> dict[str, float]:
    """Add the stat names other scoring systems expect, computed from what's there."""
    out = dict(stats)
    if "pts_allow" in stats:
        pa = round(stats["pts_allow"])
        for name, lo, hi in PTS_ALLOW_BUCKETS:
            out[name] = 1.0 if lo <= pa <= hi else 0.0
    if "yds_allow" in stats:
        ya = round(stats["yds_allow"])
        for name, lo, hi in YDS_ALLOW_BUCKETS:
            out[name] = 1.0 if lo <= ya <= hi else 0.0
    g = stats.get
    # Kicking: ESPN groups 0-39 yards, and splits 50+ into 50-59 and 60+.
    out.setdefault("fgm_0_39", g("fgm_0_19", 0) + g("fgm_20_29", 0) + g("fgm_30_39", 0))
    out.setdefault("fgmiss_0_39", g("fgmiss_0_19", 0) + g("fgmiss_20_29", 0) + g("fgmiss_30_39", 0))
    out.setdefault("fgm_50_59", g("fgm_50p", 0))
    out.setdefault("fgmiss_50_59", g("fgmiss_50p", 0))
    # Defensive return TDs: ESPN scores interception and fumble returns separately.
    if "def_td" in stats:
        out.setdefault("fum_ret_td", g("def_fum_td", 0))
        out.setdefault("int_ret_td", max(g("def_td", 0) - g("def_fum_td", 0), 0))
    return out


def project_points(stats: dict[str, float], settings: LeagueSettings, position: str | None = None) -> float:
    return fantasy_points(derive_stats(stats), settings, position)
