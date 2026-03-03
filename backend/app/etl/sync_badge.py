"""
Job: sync_badge
Legge gli eventi dal sistema Badge e aggiorna i campi picking/lavorazioni/imballo.
Schedulato ogni 5 minuti.
"""

import logging
from datetime import datetime

from sqlalchemy.orm import Session

from ..models.order_status import OrderLineStatus, SyncLog
from .connectors import get_badge_connector

logger = logging.getLogger(__name__)

# Tipi di evento riconosciuti dal sistema Badge
EVENT_HANDLERS = {}


def _event(event_type: str):
    """Decoratore per registrare un handler per un tipo di evento Badge."""
    def decorator(fn):
        EVENT_HANDLERS[event_type] = fn
        return fn
    return decorator


@_event("picking_start")
def _handle_picking_start(record: OrderLineStatus, event: dict) -> None:
    record.date_in_picking     = event["event_ts"]
    record.operatore_picking   = event.get("operatore")
    record.last_sync_badge     = datetime.utcnow()


@_event("picking_end")
def _handle_picking_end(record: OrderLineStatus, event: dict) -> None:
    record.date_fine_picking    = event["event_ts"]
    record.ubicazione_prelevati = event.get("ubicazione")
    record.last_sync_badge      = datetime.utcnow()


@_event("lavorazione_start")
def _handle_lavorazione_start(record: OrderLineStatus, event: dict) -> None:
    record.date_inizio_lavorazione_o_chk = event["event_ts"]
    record.last_sync_badge               = datetime.utcnow()


@_event("lavorazione_end")
def _handle_lavorazione_end(record: OrderLineStatus, event: dict) -> None:
    record.date_consuntivo_lavorazione_o_chk = event["event_ts"]
    record.last_sync_badge                   = datetime.utcnow()


@_event("imballo")
def _handle_imballo(record: OrderLineStatus, event: dict) -> None:
    record.date_imballo    = event["event_ts"]
    record.imballato       = True
    record.last_sync_badge = datetime.utcnow()


def run_sync_badge(db: Session) -> int:
    """
    Ingesta gli eventi Badge e aggiorna i campi corrispondenti in dash_order_status.
    Restituisce il numero di eventi elaborati.
    """
    started = datetime.utcnow()
    log = SyncLog(job_name="sync_badge", started_at=started, status="running")
    db.add(log)
    db.commit()

    count = 0
    try:
        last_ok = (
            db.query(SyncLog)
            .filter(SyncLog.job_name == "sync_badge", SyncLog.status == "ok")
            .order_by(SyncLog.started_at.desc())
            .first()
        )
        since = last_ok.started_at if last_ok else None

        connector = get_badge_connector()
        events = connector.get_events(since=since)

        for event in events:
            order_id      = event.get("order_id")
            order_line_id = event.get("order_line_id")
            event_type    = event.get("event_type")

            if not order_id or not order_line_id or not event_type:
                logger.warning(f"[sync_badge] Evento incompleto ignorato: {event}")
                continue

            handler = EVENT_HANDLERS.get(event_type)
            if not handler:
                logger.warning(f"[sync_badge] Tipo evento sconosciuto: {event_type}")
                continue

            record = db.query(OrderLineStatus).filter(
                OrderLineStatus.order_id == order_id,
                OrderLineStatus.order_line_id == order_line_id,
            ).first()

            if not record:
                logger.warning(
                    f"[sync_badge] Record non trovato per ordine {order_id}/{order_line_id}"
                )
                continue

            handler(record, event)
            count += 1

        db.commit()
        log.status = "ok"
        log.rows_upserted = count
        log.finished_at = datetime.utcnow()
        db.commit()
        logger.info(f"[sync_badge] {count} eventi elaborati.")

    except Exception as exc:
        db.rollback()
        log.status = "error"
        log.error_message = str(exc)
        log.finished_at = datetime.utcnow()
        db.commit()
        logger.error(f"[sync_badge] Errore: {exc}")

    return count
