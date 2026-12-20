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

## Run it

You need Python 3 and Node.js (the LTS version from nodejs.org). Then:

```sh
git clone https://github.com/surjadhanaAristo/fantasy-football-helper
cd fantasy-football-helper
./run.sh
```

It sets itself up the first time, then prints two addresses: one for this computer
(http://localhost:8000) and one for your phone on the same Wi-Fi. Anyone on that Wi-Fi can open
the app while it runs, so only run it on networks you trust.

### Developing

```sh
# API with auto-reload (http://localhost:8000)
cd backend && ../.venv/bin/uvicorn app.main:app --reload
# Front end with hot reload (http://localhost:5173, forwards /api to the API)
cd frontend && npm run dev
```

## Tests

```sh
./check.sh          # backend tests, front-end type check, lint and build (offline)
./check.sh --live   # also imports a real Sleeper league and builds its weekly report
                    # (set SLEEPER_USERNAME=<your username> first)
```

GitHub runs `./check.sh` on every push.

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
