"""
Job: recompute_calculated
Ricalcola tutti i campi derivati (week_*, imballato, semaforo automatico).
Schedulato ogni 10 minuti.
"""

import logging
from datetime import datetime, date

from sqlalchemy.orm import Session
from sqlalchemy import update

from ..models.order_status import OrderLineStatus, SyncLog

logger = logging.getLogger(__name__)


def iso_week(d) -> int | None:
    """Restituisce il numero di settimana ISO-8601 da una data o datetime."""
    if d is None:
        return None
    if isinstance(d, datetime):
        d = d.date()
    if isinstance(d, date):
        return d.isocalendar()[1]
    return None


def compute_semaforo(record: OrderLineStatus) -> str | None:
    """
    Regola automatica del semaforo (da adattare alle esigenze operative).

    Logica di default:
      R (Rosso)  — ordine urgente e non ancora imballato
      G (Giallo) — picking completato ma non ancora imballato
      V (Verde)  — imballato oppure spedito
      None       — stato non determinabile

    Se il semaforo è stato impostato manualmente (tramite adhoc) questa
    funzione non lo sovrascrive — la logica di override è nel job.
    """
    if record.imballato or record.date_spedizione:
        return "V"
    if record.date_fine_picking and not record.imballato:
        return "G"
    if record.urgente and not record.imballato:
        return "R"
    return None


def run_recompute(db: Session) -> int:
    """
    Ricalcola i campi derivati per tutti i record della tabella.
    Restituisce il numero di record aggiornati.
    """
    started = datetime.utcnow()
    log = SyncLog(job_name="recompute_calculated", started_at=started, status="running")
    db.add(log)
    db.commit()

    updated = 0
    try:
        records = db.query(OrderLineStatus).all()
        for r in records:
            changed = False

            # week_* derivati dalla data corrispondente
            fields_map = {
                "week_passaggio_ordine": r.date_passaggio_magazzino,
                "week_picking":          r.date_in_picking,
                "week_imballo":          r.date_imballo,
                "week_spedizione":       r.date_spedizione,
            }
            for attr, src_date in fields_map.items():
                new_val = iso_week(src_date)
                if getattr(r, attr) != new_val:
                    setattr(r, attr, new_val)
                    changed = True

            # imballato: true se date_imballo è valorizzata
            new_imballato = r.date_imballo is not None
            if r.imballato != new_imballato:
                r.imballato = new_imballato
                changed = True

            # semaforo automatico: non sovrascrivere se già impostato manualmente
            # (convenzione: se semaforo è None lo calcoliamo, altrimenti lo lasciamo)
            if r.semaforo is None:
                new_sem = compute_semaforo(r)
                if new_sem:
                    r.semaforo = new_sem
                    changed = True

            if changed:
                updated += 1

        db.commit()
        log.status = "ok"
        log.rows_upserted = updated
        log.finished_at = datetime.utcnow()
        db.commit()
        logger.info(f"[recompute] {updated} record aggiornati.")

    except Exception as exc:
        db.rollback()
        log.status = "error"
        log.error_message = str(exc)
        log.finished_at = datetime.utcnow()
        db.commit()
        logger.error(f"[recompute] Errore: {exc}")

    return updated
