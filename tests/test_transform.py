import pytest

from app.etl.transform import transform


def make_payload(**overrides):
    hourly = {
        "time": ["2025-01-01T00:00", "2025-01-01T01:00", "2025-01-01T01:00", "2025-01-01T02:00"],
        "temperature_2m": [10.123, 11.0, 11.5, None],
        "relative_humidity_2m": [50, 120, 60, None],      # 120 is invalid
        "precipitation": [0.0, -1.0, 0.2, None],           # -1 is invalid
        "wind_speed_10m": [5.0, 6.0, 7.0, None],
    }
    hourly.update(overrides)
    return {"hourly": hourly}


def test_renames_and_types():
    df = transform(make_payload())
    assert list(df.columns) == ["observed_at", "temperature_c", "humidity_pct",
                                "precipitation_mm", "wind_speed_kmh"]


def test_drops_duplicates_and_empty_rows():
    df = transform(make_payload())
    # duplicate 01:00 collapsed, all-null 02:00 dropped -> 2 rows
    assert len(df) == 2


def test_clips_invalid_values():
    df = transform(make_payload())
    assert df["humidity_pct"].max() <= 100
    assert df["precipitation_mm"].min() >= 0


def test_rounds_values():
    df = transform(make_payload())
    assert df.iloc[0]["temperature_c"] == 10.12


def test_missing_hourly_raises():
    with pytest.raises(ValueError):
        transform({})
