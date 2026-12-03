"""EXTRACT: pull hourly weather from the free Open-Meteo API (no key needed)."""
import logging
import time

import requests

from app.config import OPEN_METEO_URL, PAST_DAYS

log = logging.getLogger(__name__)
HOURLY = "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m"


def fetch_city(city: dict, past_days: int = PAST_DAYS, retries: int = 3,
               timeout: int = 30) -> dict:
    """Fetch raw JSON for one city, retrying with exponential backoff."""
    params = {
        "latitude": city["latitude"],
        "longitude": city["longitude"],
        "hourly": HOURLY,
        "past_days": past_days,
        "forecast_days": 1,
        "timezone": "UTC",
    }
    last_error = None
    for attempt in range(1, retries + 1):
        try:
            resp = requests.get(OPEN_METEO_URL, params=params, timeout=timeout)
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as exc:
            last_error = exc
            wait = 2 ** attempt
            log.warning("Fetch failed for %s (attempt %d/%d): %s; retrying in %ds",
                        city["name"], attempt, retries, exc, wait)
            time.sleep(wait)
    raise RuntimeError(f"Could not fetch {city['name']} after {retries} attempts") from last_error
