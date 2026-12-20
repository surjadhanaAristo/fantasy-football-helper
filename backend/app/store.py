"""League profiles saved in a small SQLite file, one JSON document per league."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

from app import config
from app.models import LeagueProfile, LeagueSummary


class ProfileStore:
    def __init__(self, path: Path | None = None):
        self.path = path or config.DB_PATH
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as c:
            c.execute("CREATE TABLE IF NOT EXISTS profiles (id TEXT PRIMARY KEY, data TEXT NOT NULL)")

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self.path)
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def save(self, profile: LeagueProfile) -> None:
        with self._conn() as c:
            c.execute("INSERT OR REPLACE INTO profiles (id, data) VALUES (?, ?)",
                      (profile.id, profile.model_dump_json()))

    def get(self, profile_id: str) -> LeagueProfile | None:
        with self._conn() as c:
            row = c.execute("SELECT data FROM profiles WHERE id = ?", (profile_id,)).fetchone()
        return LeagueProfile.model_validate_json(row[0]) if row else None

    def delete(self, profile_id: str) -> bool:
        with self._conn() as c:
            return c.execute("DELETE FROM profiles WHERE id = ?", (profile_id,)).rowcount > 0

    def all(self) -> list[LeagueProfile]:
        with self._conn() as c:
            rows = c.execute("SELECT data FROM profiles ORDER BY id").fetchall()
        return [LeagueProfile.model_validate_json(r[0]) for r in rows]

    def summaries(self) -> list[LeagueSummary]:
        return [summarize(p) for p in self.all()]


def summarize(p: LeagueProfile) -> LeagueSummary:
    mine = p.my_team()
    return LeagueSummary(id=p.id, platform=p.platform, league_id=p.league_id, season=p.season,
                         name=p.name, num_teams=p.settings.num_teams,
                         my_team_name=mine.name if mine else None, imported_at=p.imported_at)
