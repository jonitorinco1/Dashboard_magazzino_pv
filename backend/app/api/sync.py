from fastapi import APIRouter, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy import desc

from ..db.session import get_db
from ..models.order_status import SyncLog
from ..etl.sync_orcl  import run_sync_orcl
from ..etl.sync_badge import run_sync_badge
from ..etl.recompute  import run_recompute

router = APIRouter(prefix="/sync", tags=["sync"])


@router.get("/status")
def sync_status(db: Session = Depends(get_db)):
    """Restituisce l'ultimo run per ogni job ETL."""
    jobs = ["sync_orcl", "sync_badge", "recompute_calculated"]
    result = {}
    for job in jobs:
        last = (
            db.query(SyncLog)
            .filter(SyncLog.job_name == job)
            .order_by(desc(SyncLog.started_at))
            .first()
        )
        result[job] = {
            "last_run":      last.started_at.isoformat() if last else None,
            "status":        last.status if last else "mai eseguito",
            "rows_upserted": last.rows_upserted if last else 0,
            "error":         last.error_message if last else None,
        }
    return result


@router.post("/run/{job_name}")
def trigger_sync(
    job_name: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """Forza l'esecuzione immediata di un job ETL."""
    jobs = {
        "sync_orcl":             run_sync_orcl,
        "sync_badge":            run_sync_badge,
        "recompute_calculated":  run_recompute,
    }
    if job_name not in jobs:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Job '{job_name}' non trovato.")

    background_tasks.add_task(jobs[job_name], db)
    return {"message": f"Job '{job_name}' avviato in background."}
