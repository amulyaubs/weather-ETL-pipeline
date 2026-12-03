from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


class CityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    country: str
    latitude: float
    longitude: float


class ReadingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    observed_at: datetime
    temperature_c: float | None
    humidity_pct: float | None
    precipitation_mm: float | None
    wind_speed_kmh: float | None


class DailyStat(BaseModel):
    day: date
    avg_temp_c: float | None
    max_temp_c: float | None
    min_temp_c: float | None
    total_rain_mm: float | None


class HottestDay(BaseModel):
    day: date
    city: str
    avg_temp_c: float


class EtlRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    started_at: datetime
    finished_at: datetime | None
    status: str
    rows_extracted: int
    rows_loaded: int
    error: str | None


class Token(BaseModel):
    access_token: str
    token_type: str


class MovingAverage(BaseModel):
    day: date
    daily_avg_c: float | None
    moving_avg_c: float | None
