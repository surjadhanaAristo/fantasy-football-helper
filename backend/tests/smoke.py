"""Live end-to-end check: import every Sleeper league for a user and build its weekly report.

Run with: python -m tests.smoke <sleeper username>   (from backend/)
Uses a throwaway database, so your saved leagues are untouched.
"""

import sys
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

from app import config


def main(username: str) -> None:
    tmp = Path(tempfile.mkdtemp())
    config.DATA_DIR, config.DB_PATH = tmp, tmp / "smoke.sqlite3"
    from app.main import app

    with TestClient(app) as client:
        r = client.post("/api/sleeper/leagues", json={"username": username})
        r.raise_for_status()
        found = r.json()
        print(f"{len(found['leagues'])} league(s) for {found['display_name']} in {found['season']}")
        for lg in found["leagues"]:
            r = client.post("/api/sleeper/import", json={"league_id": lg["league_id"], "user_id": found["user_id"]})
            r.raise_for_status()
            profile = r.json()["profile"]
            print(f"  {profile['name']}: {len(profile['teams'])} teams, {len(profile['players'])} players")
            if not profile["my_team_id"]:
                print("    (no team found for this user, skipping the weekly report)")
                continue
            for week in (None, "next"):
                path = f"/api/profiles/{profile['id']}/week"
                if week == "next":
                    path += f"?week={report['week'] + 1}"
                r = client.get(path)
                r.raise_for_status()
                report = r.json()
                filled = sum(1 for s in report["lineup"] if s["current"])
                assert filled == len(report["lineup"]) or report["warnings"], "empty slots without a warning"
                assert report["expected_best"] >= report["expected_current"] - 0.01, "best lineup is worse"
                print(f"    week {report['week']}: expected {report['expected_current']} -> "
                      f"{report['expected_best']} best, {len(report['moves'])} moves, "
                      f"{len(report['waivers'])} waiver ideas")
    print("Smoke test passed.")


if __name__ == "__main__":
    if len(sys.argv) < 2 or not sys.argv[1]:
        sys.exit("Usage: python -m tests.smoke <sleeper username>  (or set SLEEPER_USERNAME)")
    main(sys.argv[1])
