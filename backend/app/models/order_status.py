from sqlalchemy import (
    Column, String, Date, DateTime, Integer, Boolean, Text, Index
)
from sqlalchemy.sql import func
from ..db.base import Base


class OrderLineStatus(Base):
    """
    Tabella denormalizzata di appoggio per la dashboard.
    Compatibile con PostgreSQL e SQL Server (nessun tipo specifico di un solo DB).
    PK composita: order_id + order_line_id
    """
    __tablename__ = "dash_order_status"

    # --- IDENTIFICATIVI ---
    order_id        = Column(String(50),  primary_key=True, nullable=False)
    order_line_id   = Column(String(50),  primary_key=True, nullable=False)

    # --- CLIENTE ---
    ragione_sociale = Column(String(255))
    customer_id     = Column(String(50))

    # --- ORDINE ---
    data_ordcl      = Column(Date)
    semaforo        = Column(String(1))   # 'V', 'G', 'R'

    # --- MAGAZZINO ---
    date_passaggio_magazzino    = Column(Date)
    week_passaggio_ordine       = Column(Integer)   # ISO week calcolata

    # --- PRODUZIONE / FLAG ---
    programmazione_assemblaggio = Column(Boolean, default=False)
    urgente                     = Column(Boolean, default=False)
    manutenzione                = Column(Boolean, default=False)
    tipologia_flag              = Column(Boolean, default=False)
    note                        = Column(Text)

    # --- CONTENUTO ---
    semilavorati_presenti       = Column(Boolean, default=False)
    commerciali_presenti        = Column(Boolean, default=False)

    # --- IMPEGNI ---
    date_fine_impegno_sl            = Column(Date)
    date_fine_impegno_commerciali   = Column(Date)

    # --- COMMESSA / SPEDIZIONE ---
    commessa_id         = Column(String(50))
    tipologia_spedizione = Column(String(100))   # Incoterm list

    # --- PICKING ---
    date_in_picking     = Column(DateTime)
    week_picking        = Column(Integer)
    date_fine_picking   = Column(DateTime)
    operatore_picking   = Column(String(100))
    ubicazione_prelevati = Column(String(100))

    # --- LAVORAZIONI ---
    date_inizio_lavorazione_o_chk      = Column(DateTime)
    date_consuntivo_lavorazione_o_chk  = Column(DateTime)

    # --- IMBALLO ---
    imballato                   = Column(Boolean, default=False)
    date_imballo                = Column(DateTime)
    week_imballo                = Column(Integer)
    tipo_imballo                = Column(String(50))   # 'Bancale+scatola', 'Solo scatola', 'Cassa', 'Montato c-cliente'
    status_pronto_attesa_imballo = Column(Boolean, default=False)
    imballi_in_attesa_spedizione = Column(Boolean, default=False)

    # --- SPEDIZIONE ---
    date_spedizione     = Column(DateTime)
    week_spedizione     = Column(Integer)
    date_consegna       = Column(Date)
    spedito_parziale    = Column(Boolean, default=False)

    # --- FATTURA ---
    anteprima_fattura_data = Column(Date)

    # --- METADATI DI SYNC ---
    last_sync_orcl  = Column(DateTime)
    last_sync_badge = Column(DateTime)
    created_at      = Column(DateTime, server_default=func.now())
    updated_at      = Column(DateTime, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        Index("ix_dash_order_id",                   "order_id"),
        Index("ix_dash_customer_id",                "customer_id"),
        Index("ix_dash_commessa_id",                "commessa_id"),
        Index("ix_dash_date_passaggio_magazzino",   "date_passaggio_magazzino"),
        Index("ix_dash_date_fine_picking",          "date_fine_picking"),
        Index("ix_dash_date_imballo",               "date_imballo"),
        Index("ix_dash_date_spedizione",            "date_spedizione"),
        Index("ix_dash_semaforo",                   "semaforo"),
    )


class AdhocAudit(Base):
    """
    Log di audit per ogni modifica ai campi adhoc.
    Traccia: chi, quando, campo, valore precedente, valore nuovo.
    """
    __tablename__ = "dash_adhoc_audit"

    id          = Column(Integer, primary_key=True, autoincrement=True)
    order_id    = Column(String(50),  nullable=False)
    order_line_id = Column(String(50), nullable=False)
    field_name  = Column(String(100), nullable=False)
    old_value   = Column(Text)
    new_value   = Column(Text)
    changed_by  = Column(String(100), nullable=False)
    changed_at  = Column(DateTime, server_default=func.now())

    __table_args__ = (
        Index("ix_audit_order",      "order_id", "order_line_id"),
        Index("ix_audit_changed_at", "changed_at"),
    )


class SyncLog(Base):
    """
    Log di esecuzione dei job ETL.
    Traccia: job, inizio, fine, esito, righe elaborate, errore.
    """
    __tablename__ = "dash_sync_log"

    id          = Column(Integer, primary_key=True, autoincrement=True)
    job_name    = Column(String(50),  nullable=False)
    started_at  = Column(DateTime,    nullable=False)
    finished_at = Column(DateTime)
    status      = Column(String(20))   # 'ok', 'error', 'running'
    rows_upserted = Column(Integer, default=0)
    error_message = Column(Text)

    __table_args__ = (
        Index("ix_synclog_job",        "job_name"),
        Index("ix_synclog_started_at", "started_at"),
    )
