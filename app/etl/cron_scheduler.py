"""Cron-style scheduler (replaces the old sleep-loop scheduler).

Runs the ETL once at startup, then on the cron schedule in ETL_CRON.
"""
import logging

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

from app.config import ETL_CRON
from app.etl.run import run_etl

log = logging.getLogger("scheduler")


def safe_run() -> None:
    try:
        run_etl()
    except Exception:
        log.exception("ETL run crashed; will retry on next schedule")


def main() -> None:
    safe_run()  # populate data right away on container start
    scheduler = BlockingScheduler(timezone="UTC")
    scheduler.add_job(
        safe_run,
        CronTrigger.from_crontab(ETL_CRON, timezone="UTC"),
        max_instances=1,      # never let two runs overlap
        coalesce=True,        # if runs were missed, run once, not many times
        misfire_grace_time=3600,
    )
    log.info("Scheduler started with cron '%s' (UTC)", ETL_CRON)
    scheduler.start()


if __name__ == "__main__":
    main()
