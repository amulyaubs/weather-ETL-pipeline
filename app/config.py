import os

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://weather:weather@localhost:5432/weather",
)
PAST_DAYS = int(os.getenv("PAST_DAYS", "7"))
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

# Scheduling: standard 5-field cron expression (minute hour day month weekday)
ETL_CRON = os.getenv("ETL_CRON", "0 2 * * *")  # every day at 02:00 UTC

# Auth (JWT). CHANGE these defaults in .env for anything beyond local development.
JWT_SECRET = os.getenv("JWT_SECRET", "dev-only-secret-change-me")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "60"))
API_USERNAME = os.getenv("API_USERNAME", "admin")
API_PASSWORD = os.getenv("API_PASSWORD", "change-me")
