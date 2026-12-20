# Fantasy Football Helper

A phone-friendly web app for managing fantasy football leagues across Sleeper and ESPN,
with one profile per league and analysis that respects each league's own settings.

## Layout

- `backend/` is the Python API (FastAPI).
  - `app/models.py` holds the platform-neutral league, team and player shapes.
  - `app/platforms/` has one importer per platform. Each one converts its data into those shapes.
  - `app/analysis/` is the analysis code (scoring now; projections and lineup decisions next).
    It only depends on `app/models.py`, so it is the place to experiment.
- `frontend/` is the web app (React + Vite), built mobile-first.

## Run it locally

```sh
# Backend (http://localhost:8000)
python3 -m venv .venv && . .venv/bin/activate
pip install -r backend/requirements-dev.txt
cd backend && uvicorn app.main:app --reload

# Front end with hot reload (http://localhost:5173, forwards /api to the backend)
cd frontend && npm install && npm run dev
```

To open it on your phone, run both on your computer and visit `http://<your-computer's-LAN-IP>:5173`
from a phone on the same Wi-Fi.

Or run everything from one server: `cd frontend && npm run build`, then start the backend. It serves the
built app at http://localhost:8000.

## Tests

```sh
cd backend && python -m pytest
```

## Importing leagues

- **Sleeper**: enter your username and pick leagues. Sleeper's API is public, so no login is needed.
- **ESPN**: paste the league's URL (or its id). Private leagues also need the `espn_s2` and `SWID`
  cookies from a signed-in browser. They are stored only in the local database, are never sent back
  to the browser, and are never committed.

## Weekly tools

Each league's **Week** tab shows, for this week or next:

- your matchup, with live scores, expected finals and a rough win probability;
- lineup moves that raise your projected score, skipping players whose games have started;
- free agents who would improve your best lineup.

Projections, live stats and NFL game status come from Sleeper's public endpoints and are
scored with each league's own rules, so they work the same for ESPN leagues. The logic lives in
`backend/app/analysis/` (`week.py`, `lineup.py`, `projections.py`); constants such as the
injury discounts and the in-game estimate sit at the top of `week.py` for tinkering.

## Data

League profiles and ESPN cookies are stored in `backend/data/ffh.sqlite3` (override with `FFH_DATA_DIR`).
The Sleeper player list is cached there for a day, as Sleeper asks.
