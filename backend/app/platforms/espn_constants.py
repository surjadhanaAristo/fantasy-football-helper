"""ESPN's numeric codes, translated to the names this app uses.

ESPN's fantasy API is undocumented. These mappings follow the community-maintained
espn-api project (github.com/cwendt94/espn-api, espn_api/football/constant.py).
"""

# Lineup slot ids -> our slot names (the same names Sleeper uses).
LINEUP_SLOTS = {
    0: "QB", 2: "RB", 3: "WRRB_FLEX", 4: "WR", 5: "REC_FLEX", 6: "TE", 7: "SUPER_FLEX",
    8: "DT", 9: "DE", 10: "LB", 11: "DL", 12: "CB", 13: "S", 14: "DB", 15: "IDP_FLEX",
    16: "DEF", 17: "K", 18: "P", 19: "HC", 20: "BN", 21: "IR", 23: "FLEX",
}
BENCH_SLOT = 20
IR_SLOT = 21
# Display order for starting slots, so lineups read QB, RB, WR, TE, flexes, K, DEF.
SLOT_ORDER = ["QB", "RB", "WR", "TE", "FLEX", "WRRB_FLEX", "REC_FLEX", "SUPER_FLEX",
              "K", "DEF", "DL", "DT", "DE", "LB", "CB", "S", "DB", "IDP_FLEX", "P", "HC"]

# A player's defaultPositionId -> position.
POSITIONS = {1: "QB", 2: "RB", 3: "WR", 4: "TE", 5: "K", 7: "P", 9: "DT", 10: "DE",
             11: "LB", 12: "CB", 13: "S", 14: "HC", 16: "DEF"}

PRO_TEAMS = {
    1: "ATL", 2: "BUF", 3: "CHI", 4: "CIN", 5: "CLE", 6: "DAL", 7: "DEN", 8: "DET", 9: "GB",
    10: "TEN", 11: "IND", 12: "KC", 13: "LV", 14: "LAR", 15: "MIA", 16: "MIN", 17: "NE",
    18: "NO", 19: "NYG", 20: "NYJ", 21: "PHI", 22: "ARI", 23: "PIT", 24: "LAC", 25: "SF",
    26: "SEA", 27: "TB", 28: "WAS", 29: "CAR", 30: "JAX", 33: "BAL", 34: "HOU",
}

INJURY_STATUS = {
    "QUESTIONABLE": "Questionable", "DOUBTFUL": "Doubtful", "OUT": "Out",
    "INJURY_RESERVE": "IR", "SUSPENSION": "Sus", "PROBABLE": "Probable", "DAY_TO_DAY": "DTD",
}

# Scoring stat ids -> Sleeper stat names. Value is (name, divisor): ESPN's "every N yards"
# rules become a per-yard rate, so 1 point per 25 passing yards is pass_yd = 0.04.
SCORING_STATS: dict[int, tuple[str, float]] = {
    0: ("pass_att", 1), 1: ("pass_cmp", 1), 2: ("pass_inc", 1), 3: ("pass_yd", 1), 4: ("pass_td", 1),
    5: ("pass_yd", 5), 6: ("pass_yd", 10), 7: ("pass_yd", 20), 8: ("pass_yd", 25), 9: ("pass_yd", 50),
    10: ("pass_yd", 100),
    15: ("bonus_pass_td_40p", 1), 16: ("bonus_pass_td_50p", 1),
    17: ("bonus_pass_yd_300", 1), 18: ("bonus_pass_yd_400", 1), 19: ("pass_2pt", 1), 20: ("pass_int", 1),
    23: ("rush_att", 1), 24: ("rush_yd", 1), 25: ("rush_td", 1), 26: ("rush_2pt", 1),
    27: ("rush_yd", 5), 28: ("rush_yd", 10), 29: ("rush_yd", 20), 30: ("rush_yd", 25), 31: ("rush_yd", 50),
    32: ("rush_yd", 100),
    35: ("bonus_rush_td_40p", 1), 36: ("bonus_rush_td_50p", 1),
    37: ("bonus_rush_yd_100", 1), 38: ("bonus_rush_yd_200", 1),
    41: ("rec", 1), 42: ("rec_yd", 1), 43: ("rec_td", 1), 44: ("rec_2pt", 1),
    45: ("bonus_rec_td_40p", 1), 46: ("bonus_rec_td_50p", 1),
    47: ("rec_yd", 5), 48: ("rec_yd", 10), 49: ("rec_yd", 20), 50: ("rec_yd", 25), 51: ("rec_yd", 50),
    52: ("rec_yd", 100), 53: ("rec", 1),
    56: ("bonus_rec_yd_100", 1), 57: ("bonus_rec_yd_200", 1), 58: ("rec_tgt", 1),
    63: ("fum_rec_td", 1), 64: ("pass_sack", 1), 68: ("fum", 1), 72: ("fum_lost", 1),
    74: ("fgm_50p", 1), 76: ("fgmiss_50p", 1), 77: ("fgm_40_49", 1), 79: ("fgmiss_40_49", 1),
    80: ("fgm_0_39", 1), 82: ("fgmiss_0_39", 1), 83: ("fgm", 1), 84: ("fga", 1), 85: ("fgmiss", 1),
    86: ("xpm", 1), 87: ("xpa", 1), 88: ("xpmiss", 1),
    89: ("pts_allow_0", 1), 90: ("pts_allow_1_6", 1), 91: ("pts_allow_7_13", 1),
    92: ("pts_allow_14_17", 1), 93: ("blk_kick_ret_td", 1), 94: ("def_td", 1), 95: ("int", 1),
    96: ("fum_rec", 1), 97: ("blk_kick", 1), 98: ("safe", 1), 99: ("sack", 1),
    101: ("kr_td", 1), 102: ("pr_td", 1), 103: ("int_ret_td", 1), 104: ("fum_ret_td", 1),
    106: ("ff", 1), 107: ("tkl_ast", 1), 108: ("tkl_solo", 1), 109: ("tkl", 1), 113: ("def_pass_def", 1),
    114: ("kr_yd", 1), 115: ("pr_yd", 1), 120: ("pts_allow", 1),
    121: ("pts_allow_18_21", 1), 122: ("pts_allow_22_27", 1), 123: ("pts_allow_28_34", 1),
    124: ("pts_allow_35_45", 1), 125: ("pts_allow_46p", 1), 127: ("yds_allow", 1),
    128: ("yds_allow_0_99", 1), 129: ("yds_allow_100_199", 1), 130: ("yds_allow_200_299", 1),
    131: ("yds_allow_300_349", 1), 132: ("yds_allow_350_399", 1), 133: ("yds_allow_400_449", 1),
    134: ("yds_allow_450_499", 1), 135: ("yds_allow_500_549", 1), 136: ("yds_allow_550p", 1),
    198: ("fgm_50_59", 1), 200: ("fgmiss_50_59", 1), 201: ("fgm_60p", 1), 203: ("fgmiss_60p", 1),
    204: ("off_2pt_ret", 1), 205: ("def_2pt", 1), 206: ("def_2pt", 1),
    207: ("off_1pt_safe", 1), 208: ("def_1pt_safe", 1), 209: ("def_1pt_safe", 1),
    211: ("pass_fd", 1), 212: ("rush_fd", 1), 213: ("rec_fd", 1),
}
