"""
Scheduler APScheduler integrato con FastAPI lifespan.
I job girano in background senza bloccare le API.
"""

import logging
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from ..db.session import SessionLocal
from .sync_orcl  import run_sync_orcl
from .sync_badge import run_sync_badge
from .recompute  import run_recompute

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler(timezone="Europe/Rome")


def _job(fn):
    """Wrapper: crea una sessione DB, esegue il job, la chiude."""
    def wrapper():
        db = SessionLocal()
        try:
            fn(db)
        except Exception as exc:
            logger.error(f"Job {fn.__name__} fallito: {exc}")
        finally:
            db.close()
    wrapper.__name__ = fn.__name__
    return wrapper


def start_scheduler():
    scheduler.add_job(
        _job(run_sync_orcl),
        trigger=IntervalTrigger(minutes=10),
        id="sync_orcl",
        replace_existing=True,
        max_instances=1,       # evita sovrapposizioni
    )
    scheduler.add_job(
        _job(run_sync_badge),
        trigger=IntervalTrigger(minutes=5),
        id="sync_badge",
        replace_existing=True,
        max_instances=1,
    )
    scheduler.add_job(
        _job(run_recompute),
        trigger=IntervalTrigger(minutes=10),
        id="recompute_calculated",
        replace_existing=True,
        max_instances=1,
    )
    scheduler.start()
    logger.info("Scheduler avviato: sync_orcl(10m), sync_badge(5m), recompute(10m)")


def stop_scheduler():
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("Scheduler fermato.")
