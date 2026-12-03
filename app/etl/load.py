"""LOAD: idempotent upserts into PostgreSQL (re-running never duplicates rows)."""
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import City, WeatherReading

CHUNK = 1000


def upsert_city(session: Session, city: dict) -> int:
    stmt = (
        insert(City)
        .values(**city)
        .on_conflict_do_update(
            index_elements=["name"],
            set_={"country": city["country"], "latitude": city["latitude"],
                  "longitude": city["longitude"]},
        )
        .returning(City.id)
    )
    return session.execute(stmt).scalar_one()


def upsert_readings(session: Session, city_id: int, df) -> int:
    """Insert new readings, update existing (same city + timestamp). Returns rows written."""
    records = [{**row, "city_id": city_id} for row in df.to_dict(orient="records")]
    written = 0
    for i in range(0, len(records), CHUNK):
        chunk = records[i:i + CHUNK]
        stmt = insert(WeatherReading).values(chunk)
        stmt = stmt.on_conflict_do_update(
            constraint="uq_city_observed",
            set_={
                "temperature_c": stmt.excluded.temperature_c,
                "humidity_pct": stmt.excluded.humidity_pct,
                "precipitation_mm": stmt.excluded.precipitation_mm,
                "wind_speed_kmh": stmt.excluded.wind_speed_kmh,
            },
        )
        session.execute(stmt)
        written += len(chunk)
    return written
