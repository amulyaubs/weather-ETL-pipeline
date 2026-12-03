from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.main import app
from app.db import Base, get_db
from app.models import City, WeatherReading


@pytest.fixture()
def client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False},
                           poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)

    with Session() as s:
        city = City(name="Testville", country="Nowhere", latitude=1.0, longitude=2.0)
        s.add(city)
        s.flush()
        for hour, temp in enumerate([10.0, 20.0]):
            s.add(WeatherReading(city_id=city.id, observed_at=datetime(2025, 1, 1, hour),
                                 temperature_c=temp, humidity_pct=50,
                                 precipitation_mm=1.0, wind_speed_kmh=5))
        # two more days (one reading each) for moving-average testing
        for day, temp in [(2, 30.0), (3, 40.0)]:
            s.add(WeatherReading(city_id=city.id, observed_at=datetime(2025, 1, day, 12),
                                 temperature_c=temp, humidity_pct=50,
                                 precipitation_mm=0.0, wind_speed_kmh=5))
        s.commit()

    def override():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture()
def auth(client):
    """Log in with the default dev credentials and return auth headers."""
    resp = client.post("/auth/token", data={"username": "admin", "password": "change-me"})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_cities(client, auth):
    data = client.get("/cities", headers=auth).json()
    assert data[0]["name"] == "Testville"


def test_weather_for_city(client, auth):
    data = client.get("/weather/testville", headers=auth).json()   # case-insensitive
    assert len(data) == 4


def test_unknown_city_404(client, auth):
    assert client.get("/weather/Atlantis", headers=auth).status_code == 404


def test_daily_stats(client, auth):
    data = client.get("/stats/daily/Testville", headers=auth).json()
    by_day = {d["day"]: d for d in data}
    assert by_day["2025-01-01"]["avg_temp_c"] == 15.0
    assert by_day["2025-01-01"]["total_rain_mm"] == 2.0


def test_moving_average(client, auth):
    data = client.get("/stats/moving-average/Testville?window=2", headers=auth).json()
    by_day = {d["day"]: d for d in data}
    # daily avgs: Jan1=15, Jan2=30, Jan3=40 -> 2-day moving avg on Jan3 = (30+40)/2
    assert by_day["2025-01-03"]["moving_avg_c"] == 35.0
    assert by_day["2025-01-01"]["moving_avg_c"] == 15.0   # not enough history: uses what exists


def test_protected_endpoint_requires_token(client):
    assert client.get("/cities").status_code == 401


def test_bad_token_rejected(client):
    r = client.get("/cities", headers={"Authorization": "Bearer not-a-real-token"})
    assert r.status_code == 401


def test_wrong_password_rejected(client):
    r = client.post("/auth/token", data={"username": "admin", "password": "wrong"})
    assert r.status_code == 401
