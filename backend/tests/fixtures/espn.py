"""A hand-made ESPN league response, in the shape lm-api-reads.fantasy.espn.com returns."""

SWID = "{ABCD-1234}"


def entry(pid, slot, name, pos, team, injury="ACTIVE"):
    return {"playerId": pid, "lineupSlotId": slot, "injuryStatus": injury,
            "playerPoolEntry": {"player": {"id": pid, "fullName": name, "defaultPositionId": pos,
                                           "proTeamId": team, "injuryStatus": injury}}}


LEAGUE = {
    "id": 555,
    "seasonId": 2026,
    "members": [{"id": SWID, "displayName": "ari"}, {"id": "{OTHER}", "displayName": "sam"}],
    "settings": {
        "name": "Office League",
        "size": 2,
        "rosterSettings": {"lineupSlotCounts": {"0": 1, "2": 2, "4": 2, "6": 1, "23": 1, "16": 1,
                                                "17": 1, "20": 2, "21": 1, "7": 0}},
        "scheduleSettings": {"matchupPeriodCount": 14, "playoffTeamCount": 4},
        "scoringSettings": {"scoringItems": [
            {"statId": 3, "points": 0.04}, {"statId": 4, "points": 4}, {"statId": 20, "points": -2},
            {"statId": 24, "points": 0.1}, {"statId": 25, "points": 6},
            {"statId": 42, "points": 0.1}, {"statId": 43, "points": 6},
            {"statId": 53, "points": 1, "pointsOverrides": {"6": 1.5}},
            {"statId": 80, "points": 3}, {"statId": 99, "points": 0, "pointsOverrides": {"16": 1.0}}, {"statId": 999, "points": 2},
        ]},
    },
    "teams": [
        {"id": 1, "name": "Ari's Aces", "abbrev": "ACE", "owners": [SWID],
         "record": {"overall": {"wins": 9, "losses": 5, "ties": 0, "pointsFor": 1600.42, "pointsAgainst": 1500.1}},
         "roster": {"entries": [
             entry(3139477, 0, "Patrick Mahomes", 1, 12),
             entry(4430807, 2, "Bijan Robinson", 2, 1),
             entry(4262921, 4, "Justin Jefferson", 3, 16, "QUESTIONABLE"),
             entry(4241478, 6, "Trey McBride", 4, 22),
             entry(4569618, 23, "Garrett Wilson", 3, 20),
             entry(-16012, 16, "Chiefs D/ST", 16, 12),
             entry(3054850, 20, "Tyler Allgeier", 2, 1),
             entry(4372016, 21, "Tyler Shough", 1, 18, "INJURY_RESERVE"),
         ]}},
        {"id": 2, "location": "Sam's", "nickname": "Squad", "owners": ["{OTHER}"],
         "record": {"overall": {"wins": 5, "losses": 9}}, "roster": {"entries": []}},
    ],
}
