"""TRANSFORM: clean and validate raw API JSON with Pandas."""
import pandas as pd

COLUMN_MAP = {
    "time": "observed_at",
    "temperature_2m": "temperature_c",
    "relative_humidity_2m": "humidity_pct",
    "precipitation": "precipitation_mm",
    "wind_speed_10m": "wind_speed_kmh",
}
METRICS = ["temperature_c", "humidity_pct", "precipitation_mm", "wind_speed_kmh"]


def transform(payload: dict) -> pd.DataFrame:
    """Raw Open-Meteo payload -> clean DataFrame ready to load."""
    hourly = payload.get("hourly")
    if not hourly or "time" not in hourly:
        raise ValueError("Payload has no hourly data")

    df = pd.DataFrame(hourly).rename(columns=COLUMN_MAP)

    # Types: timestamps and numbers (bad values become NaN/NaT instead of crashing)
    df["observed_at"] = pd.to_datetime(df["observed_at"], errors="coerce")
    for col in METRICS:
        df[col] = pd.to_numeric(df.get(col), errors="coerce")

    # Validation / cleaning
    df = df.dropna(subset=["observed_at"])
    df = df.dropna(subset=METRICS, how="all")            # drop rows with no data at all
    df = df.drop_duplicates(subset=["observed_at"], keep="last")
    df["humidity_pct"] = df["humidity_pct"].clip(0, 100)
    df["precipitation_mm"] = df["precipitation_mm"].clip(lower=0)
    df["wind_speed_kmh"] = df["wind_speed_kmh"].clip(lower=0)
    df = df[df["temperature_c"].between(-90, 60) | df["temperature_c"].isna()]

    df[METRICS] = df[METRICS].round(2)
    # NaN -> None so SQL stores NULL
    df = df.astype(object).where(df.notna(), None)
    return df.sort_values("observed_at").reset_index(drop=True)
