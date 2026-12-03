"""Orchestrates one ETL run: extract -> transform -> load, and logs it to etl_runs."""
import logging
from datetime import datetime, timezone

from app.db import Base, SessionLocal, engine
from app.etl.cities import CITIES
from app.etl.extract import fetch_city
from app.etl.load import upsert_city, upsert_readings
from app.etl.transform import transform
from app.models import EtlRun

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("etl")


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def run_etl() -> EtlRun:
    Base.metadata.create_all(engine)
    with SessionLocal() as session:
        run = EtlRun(started_at=_now(), status="running")
        session.add(run)
        session.commit()

        errors, extracted, loaded = [], 0, 0
        for city in CITIES:
            try:
                payload = fetch_city(city)                       # E
                df = transform(payload)                          # T
                extracted += len(df)
                city_id = upsert_city(session, city)             # L
                loaded += upsert_readings(session, city_id, df)
                session.commit()                                 # one commit per city
                log.info("Loaded %d rows for %s", len(df), city["name"])
            except Exception as exc:                             # keep going on failure
                session.rollback()
                errors.append(f"{city['name']}: {exc}")
                log.exception("City %s failed", city["name"])

        run.finished_at = _now()
        run.rows_extracted = extracted
        run.rows_loaded = loaded
        run.error = "\n".join(errors) or None
        if not errors:
            run.status = "success"
        elif loaded:
            run.status = "partial"
        else:
            run.status = "failed"
        session.commit()
        log.info("ETL run %s: %s (%d rows)", run.id, run.status, loaded)
        return run


if __name__ == "__main__":
    run_etl()
