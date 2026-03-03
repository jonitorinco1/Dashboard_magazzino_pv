"""
Job: sync_orcl
Legge i dati da Oracle (ORDCL) e fa upsert in dash_order_status.
Schedulato ogni 10 minuti.
"""

import logging
from datetime import datetime

from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert as pg_insert

from ..models.order_status import OrderLineStatus, SyncLog
from ..core.config import settings
from .connectors import get_oracle_connector

logger = logging.getLogger(__name__)


def _upsert_record(db: Session, row: dict) -> None:
    """
    Upsert compatibile PostgreSQL (ON CONFLICT DO UPDATE).
    Per SQL Server si usa MERGE — vedi _upsert_record_mssql().
    """
    stmt = pg_insert(OrderLineStatus).values(
        order_id=row["order_id"],
        order_line_id=row["order_line_id"],
        ragione_sociale=row.get("ragione_sociale"),
        customer_id=row.get("customer_id"),
        data_ordcl=row.get("data_ordcl"),
        commessa_id=row.get("commessa_id"),
        date_passaggio_magazzino=row.get("date_passaggio_magazzino"),
        date_fine_impegno_sl=row.get("date_fine_impegno_sl"),
        date_fine_impegno_commerciali=row.get("date_fine_impegno_commerciali"),
        semilavorati_presenti=row.get("semilavorati_presenti", False),
        commerciali_presenti=row.get("commerciali_presenti", False),
        date_spedizione=row.get("date_spedizione"),
        date_consegna=row.get("date_consegna"),
        anteprima_fattura_data=row.get("anteprima_fattura_data"),
        last_sync_orcl=datetime.utcnow(),
    ).on_conflict_do_update(
        index_elements=["order_id", "order_line_id"],
        set_={
            "ragione_sociale":              row.get("ragione_sociale"),
            "customer_id":                  row.get("customer_id"),
            "data_ordcl":                   row.get("data_ordcl"),
            "commessa_id":                  row.get("commessa_id"),
            "date_passaggio_magazzino":     row.get("date_passaggio_magazzino"),
            "date_fine_impegno_sl":         row.get("date_fine_impegno_sl"),
            "date_fine_impegno_commerciali": row.get("date_fine_impegno_commerciali"),
            "semilavorati_presenti":        row.get("semilavorati_presenti", False),
            "commerciali_presenti":         row.get("commerciali_presenti", False),
            "date_spedizione":              row.get("date_spedizione"),
            "date_consegna":                row.get("date_consegna"),
            "anteprima_fattura_data":       row.get("anteprima_fattura_data"),
            "last_sync_orcl":               datetime.utcnow(),
        },
    )
    db.execute(stmt)


def _upsert_record_mssql(db: Session, row: dict) -> None:
    """
    Upsert per SQL Server tramite MERGE.
    Attivato automaticamente quando DATABASE_URL contiene 'mssql'.
    """
    existing = db.query(OrderLineStatus).filter(
        OrderLineStatus.order_id == row["order_id"],
        OrderLineStatus.order_line_id == row["order_line_id"],
    ).first()

    if existing:
        existing.ragione_sociale              = row.get("ragione_sociale")
        existing.customer_id                  = row.get("customer_id")
        existing.data_ordcl                   = row.get("data_ordcl")
        existing.commessa_id                  = row.get("commessa_id")
        existing.date_passaggio_magazzino     = row.get("date_passaggio_magazzino")
        existing.date_fine_impegno_sl         = row.get("date_fine_impegno_sl")
        existing.date_fine_impegno_commerciali = row.get("date_fine_impegno_commerciali")
        existing.semilavorati_presenti        = row.get("semilavorati_presenti", False)
        existing.commerciali_presenti         = row.get("commerciali_presenti", False)
        existing.date_spedizione              = row.get("date_spedizione")
        existing.date_consegna                = row.get("date_consegna")
        existing.anteprima_fattura_data       = row.get("anteprima_fattura_data")
        existing.last_sync_orcl               = datetime.utcnow()
    else:
        db.add(OrderLineStatus(
            order_id=row["order_id"],
            order_line_id=row["order_line_id"],
            ragione_sociale=row.get("ragione_sociale"),
            customer_id=row.get("customer_id"),
            data_ordcl=row.get("data_ordcl"),
            commessa_id=row.get("commessa_id"),
            date_passaggio_magazzino=row.get("date_passaggio_magazzino"),
            date_fine_impegno_sl=row.get("date_fine_impegno_sl"),
            date_fine_impegno_commerciali=row.get("date_fine_impegno_commerciali"),
            semilavorati_presenti=row.get("semilavorati_presenti", False),
            commerciali_presenti=row.get("commerciali_presenti", False),
            date_spedizione=row.get("date_spedizione"),
            date_consegna=row.get("date_consegna"),
            anteprima_fattura_data=row.get("anteprima_fattura_data"),
            last_sync_orcl=datetime.utcnow(),
        ))


def run_sync_orcl(db: Session) -> int:
    """
    Esegue la sincronizzazione da Oracle.
    Restituisce il numero di record elaborati.
    """
    started = datetime.utcnow()
    log = SyncLog(job_name="sync_orcl", started_at=started, status="running")
    db.add(log)
    db.commit()

    count = 0
    is_mssql = "mssql" in settings.DATABASE_URL.lower()

    try:
        # Recupera l'ultimo sync riuscito per il delta
        last_ok = (
            db.query(SyncLog)
            .filter(SyncLog.job_name == "sync_orcl", SyncLog.status == "ok")
            .order_by(SyncLog.started_at.desc())
            .first()
        )
        since = last_ok.started_at if last_ok else None

        connector = get_oracle_connector()
        rows = connector.fetch_order_lines(since=since)

        for row in rows:
            if is_mssql:
                _upsert_record_mssql(db, row)
            else:
                _upsert_record(db, row)
            count += 1

        db.commit()
        log.status = "ok"
        log.rows_upserted = count
        log.finished_at = datetime.utcnow()
        db.commit()
        logger.info(f"[sync_orcl] {count} record upsertati.")

    except Exception as exc:
        db.rollback()
        log.status = "error"
        log.error_message = str(exc)
        log.finished_at = datetime.utcnow()
        db.commit()
        logger.error(f"[sync_orcl] Errore: {exc}")

    return count
