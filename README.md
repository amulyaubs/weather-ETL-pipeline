# Weather ETL Pipeline + REST API

An end-to-end data project: **Extract** hourly weather from the free Open-Meteo API,
**Transform/validate** it with Pandas, **Load** it idempotently into **PostgreSQL**
with SQLAlchemy, and **serve** analytics through a **FastAPI** REST API.
Runs fully in **Docker Compose**, with **pytest** tests and **GitHub Actions** CI.

```
Open-Meteo API -> extract.py -> transform.py (Pandas) -> load.py (upsert) -> PostgreSQL -> FastAPI
                                 \_ run.py logs every run to etl_runs  _/
```

## Software to install
| Software | Why | Link |
|---|---|---|
| Git | version control | https://git-scm.com |
| Docker Desktop | runs Postgres, API, ETL | https://www.docker.com/products/docker-desktop |
| Python 3.12 | only needed to run tests locally | https://www.python.org |
| VS Code | editor | https://code.visualstudio.com |
| DBeaver (optional) | browse the database, run SQL | https://dbeaver.io |

## Run it (Docker)
```bash
cp .env.example .env
docker compose up --build
```
- API docs: http://localhost:8000/docs
- The `etl` service loads data on startup and then on the cron schedule `ETL_CRON` (default: daily 02:00 UTC).
- Run the ETL manually any time: `docker compose run --rm etl python -m app.etl.run`
- Open a SQL shell: `docker compose exec db psql -U weather -d weather`
  then paste queries from `sql/queries.sql`.

## Run tests (local Python)
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest -q
```

## Authentication (JWT)
All data endpoints need a token. Get one, then send it as a Bearer header:
```bash
TOKEN=$(curl -s -X POST localhost:8000/auth/token -d "username=admin&password=change-me" | python -c "import sys,json; print(json.load(sys.stdin)['access_token'])")
curl -H "Authorization: Bearer $TOKEN" localhost:8000/cities
```
Or in the browser: open `/docs`, click **Authorize**, and log in.

## API endpoints
| Endpoint | What it does |
|---|---|
| `GET /health` | liveness check (public) |
| `POST /auth/token` | log in, returns a JWT (public) |
| `GET /cities` | tracked cities |
| `GET /weather/{city}?start=&end=&limit=` | hourly readings |
| `GET /stats/daily/{city}` | daily avg/min/max temp, rainfall (GROUP BY) |
| `GET /stats/hottest` | hottest city per day (window function RANK) |
| `GET /stats/moving-average/{city}?window=7` | N-day moving average of daily temp (window frame) |
| `GET /etl/runs` | ETL run history and status |

## Project layout
```
app/etl/        extract.py, transform.py, load.py, run.py, cron_scheduler.py, cities.py
app/auth.py     JWT login + token validation
app/api/        main.py (endpoints), schemas.py (Pydantic)
app/models.py   SQLAlchemy models        app/db.py  engine/session
sql/            schema.sql (tables, FK, unique, index), queries.sql (7 showcase queries)
tests/          test_transform.py, test_api.py
.github/        CI: pytest + docker build
```

## Design decisions (good interview answers)
- **Idempotent loads:** `INSERT ... ON CONFLICT DO UPDATE` on `(city_id, observed_at)`, so reruns never duplicate rows.
- **Index on `(city_id, observed_at)`:** serves the most common query, readings for a city in a time range.
- **Resilience:** retries with exponential backoff; one failing city doesn't stop the run; each run is recorded as success/partial/failed in `etl_runs`.
- **Validation:** type coercion, dedupe, range clipping (humidity 0-100, no negative rain), drop empty rows.
- **Separation of concerns:** extract/transform/load are separate modules, so transform is unit-testable without network or DB.

## 30-second explanation
"I built an ETL pipeline that pulls hourly weather data from a public API, validates it with Pandas,
and upserts it into PostgreSQL through SQLAlchemy. It's idempotent, so reruns are safe. A FastAPI
service exposes analytics built on SQL aggregates and window functions, and everything runs in
Docker Compose with pytest and GitHub Actions CI."

## Ideas to extend (each adds resume value)
1. Alembic migrations instead of `create_all`.
2. Deploy to a cheap Linode/Akamai VM and keep it live.
3. Store users in a database with hashed passwords (bcrypt/argon2) and add refresh tokens.
4. Replace the APScheduler container with Apache Airflow (DAG: extract >> transform >> load).
5. Add a data-quality check task and alert (email/Slack) when a run fails.
# weather-ETL-pipeline
# weather-ETL-pipeline
