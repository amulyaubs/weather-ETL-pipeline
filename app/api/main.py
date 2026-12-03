from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import desc, func, select, text
from sqlalchemy.orm import Session

from app.api import schemas
from app.auth import authenticate, create_access_token, get_current_user
from app.db import Base, engine, get_db
from app.models import City, EtlRun, WeatherReading


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)   # no-op if schema.sql already created tables
    yield


app = FastAPI(title="Weather ETL API", version="1.1.0", lifespan=lifespan)

# Every data endpoint requires a valid JWT; only /health and /auth/token are public.
protected = [Depends(get_current_user)]


def _get_city(db: Session, name: str) -> City:
    city = db.scalar(select(City).where(func.lower(City.name) == name.lower()))
    if not city:
        raise HTTPException(status_code=404, detail=f"City '{name}' not found")
    return city


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/auth/token", response_model=schemas.Token)
def login(form: OAuth2PasswordRequestForm = Depends()):
    if not authenticate(form.username, form.password):
        raise HTTPException(status_code=401, detail="Incorrect username or password",
                            headers={"WWW-Authenticate": "Bearer"})
    return {"access_token": create_access_token(form.username), "token_type": "bearer"}


@app.get("/cities", dependencies=protected, response_model=list[schemas.CityOut])
def list_cities(db: Session = Depends(get_db)):
    return db.scalars(select(City).order_by(City.name)).all()


@app.get("/weather/{city}", dependencies=protected, response_model=list[schemas.ReadingOut])
def city_weather(
    city: str,
    start: datetime | None = None,
    end: datetime | None = None,
    limit: int = Query(168, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    c = _get_city(db, city)
    q = select(WeatherReading).where(WeatherReading.city_id == c.id)
    if start:
        q = q.where(WeatherReading.observed_at >= start)
    if end:
        q = q.where(WeatherReading.observed_at <= end)
    q = q.order_by(desc(WeatherReading.observed_at)).limit(limit)
    return db.scalars(q).all()


@app.get("/stats/daily/{city}", dependencies=protected, response_model=list[schemas.DailyStat])
def daily_stats(city: str, db: Session = Depends(get_db)):
    c = _get_city(db, city)
    day = func.date(WeatherReading.observed_at).label("day")
    q = (
        select(
            day,
            func.round(func.avg(WeatherReading.temperature_c), 1).label("avg_temp_c"),
            func.max(WeatherReading.temperature_c).label("max_temp_c"),
            func.min(WeatherReading.temperature_c).label("min_temp_c"),
            func.round(func.sum(WeatherReading.precipitation_mm), 1).label("total_rain_mm"),
        )
        .where(WeatherReading.city_id == c.id)
        .group_by(day)
        .order_by(desc(day))
    )
    return [dict(r._mapping) for r in db.execute(q)]


HOTTEST_SQL = text("""
    SELECT day, name AS city, avg_temp_c FROM (
        SELECT DATE(r.observed_at) AS day, c.name,
               ROUND(CAST(AVG(r.temperature_c) AS numeric), 1) AS avg_temp_c,
               RANK() OVER (PARTITION BY DATE(r.observed_at)
                            ORDER BY AVG(r.temperature_c) DESC) AS rnk
        FROM weather_readings r JOIN cities c ON c.id = r.city_id
        GROUP BY DATE(r.observed_at), c.name
    ) t
    WHERE rnk = 1
    ORDER BY day DESC
""")


@app.get("/stats/hottest", dependencies=protected, response_model=list[schemas.HottestDay])
def hottest_city_per_day(db: Session = Depends(get_db)):
    """Window-function query: hottest city for each day."""
    return [dict(r._mapping) for r in db.execute(HOTTEST_SQL)]


@app.get("/etl/runs", dependencies=protected, response_model=list[schemas.EtlRunOut])
def etl_runs(limit: int = Query(10, ge=1, le=100), db: Session = Depends(get_db)):
    return db.scalars(select(EtlRun).order_by(desc(EtlRun.started_at)).limit(limit)).all()


@app.get("/stats/moving-average/{city}", dependencies=protected,
         response_model=list[schemas.MovingAverage])
def moving_average(city: str, window: int = Query(7, ge=2, le=60),
                   db: Session = Depends(get_db)):
    """N-day moving average of daily temperature (window function with a frame)."""
    c = _get_city(db, city)
    # `window` is validated as an int in [2, 60] above, so formatting it into the SQL is safe.
    sql = text(f"""
        WITH daily AS (
            SELECT DATE(observed_at) AS day, AVG(temperature_c) AS avg_temp
            FROM weather_readings
            WHERE city_id = :city_id
            GROUP BY DATE(observed_at)
        )
        SELECT day,
               ROUND(CAST(avg_temp AS numeric), 1) AS daily_avg_c,
               ROUND(CAST(AVG(avg_temp) OVER (
                   ORDER BY day ROWS BETWEEN {window - 1} PRECEDING AND CURRENT ROW
               ) AS numeric), 1) AS moving_avg_c
        FROM daily
        ORDER BY day DESC
    """)
    return [dict(r._mapping) for r in db.execute(sql, {"city_id": c.id})]
