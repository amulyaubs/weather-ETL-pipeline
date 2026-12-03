-- Practice / showcase queries (PostgreSQL). Run in psql or DBeaver.

-- 1) Daily average temperature per city (GROUP BY + JOIN)
SELECT c.name, DATE(r.observed_at) AS day,
       ROUND(AVG(r.temperature_c)::numeric, 1) AS avg_temp_c
FROM weather_readings r
JOIN cities c ON c.id = r.city_id
GROUP BY c.name, DATE(r.observed_at)
ORDER BY day DESC, c.name;

-- 2) Hottest city each day (window function RANK)
SELECT day, name, avg_temp_c
FROM (
    SELECT DATE(r.observed_at) AS day, c.name,
           ROUND(AVG(r.temperature_c)::numeric, 1) AS avg_temp_c,
           RANK() OVER (PARTITION BY DATE(r.observed_at)
                        ORDER BY AVG(r.temperature_c) DESC) AS rnk
    FROM weather_readings r
    JOIN cities c ON c.id = r.city_id
    GROUP BY DATE(r.observed_at), c.name
) t
WHERE rnk = 1
ORDER BY day DESC;

-- 3) 7-day moving average of daily temperature per city (window frame)
WITH daily AS (
    SELECT city_id, DATE(observed_at) AS day, AVG(temperature_c) AS avg_temp
    FROM weather_readings
    GROUP BY city_id, DATE(observed_at)
)
SELECT c.name, d.day,
       ROUND(AVG(d.avg_temp) OVER (
           PARTITION BY d.city_id ORDER BY d.day
           ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)::numeric, 1) AS moving_avg_7d
FROM daily d
JOIN cities c ON c.id = d.city_id
ORDER BY c.name, d.day;

-- 4) Total rainfall per city, only cities above 5 mm (HAVING)
SELECT c.name, ROUND(SUM(r.precipitation_mm)::numeric, 1) AS total_rain_mm
FROM weather_readings r
JOIN cities c ON c.id = r.city_id
GROUP BY c.name
HAVING SUM(r.precipitation_mm) > 5
ORDER BY total_rain_mm DESC;

-- 5) Day-over-day temperature change (LAG)
WITH daily AS (
    SELECT city_id, DATE(observed_at) AS day, AVG(temperature_c) AS avg_temp
    FROM weather_readings GROUP BY city_id, DATE(observed_at)
)
SELECT c.name, d.day,
       ROUND((d.avg_temp - LAG(d.avg_temp) OVER (
           PARTITION BY d.city_id ORDER BY d.day))::numeric, 1) AS change_c
FROM daily d JOIN cities c ON c.id = d.city_id
ORDER BY c.name, d.day;

-- 6) ETL monitoring: recent runs
SELECT id, started_at, status, rows_extracted, rows_loaded, error
FROM etl_runs ORDER BY started_at DESC LIMIT 10;

-- 7) Data quality: cities with missing readings in the last 24h of data
SELECT c.name, COUNT(*) FILTER (WHERE r.temperature_c IS NULL) AS null_temps
FROM cities c LEFT JOIN weather_readings r ON r.city_id = c.id
GROUP BY c.name
ORDER BY null_temps DESC;
