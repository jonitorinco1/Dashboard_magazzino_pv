"""
Connettori per le sorgenti esterne: Oracle (ORDCL) e Badge.

Come adattarli alla vostra infrastruttura:
  - OracleConnector: impostare ORCL_DSN, ORCL_USER, ORCL_PASSWORD in .env
    e sostituire le query placeholder con quelle reali sul vostro schema ORDCL.
  - BadgeConnector: implementare get_events() in base all'interfaccia del
    sistema Badge (può essere un DB, un'API REST, un file CSV, ecc.).
"""

import logging
from contextlib import contextmanager
from datetime import datetime
from typing import Iterator, List, Dict, Any

from ..core.config import settings

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# Oracle connector
# ─────────────────────────────────────────────────────────────────────────────

class OracleConnector:
    """
    Wrapper per la connessione a Oracle (ORDCL).
    Usa oracledb in thin mode (nessun Oracle Instant Client necessario).
    """

    def __init__(self):
        self._dsn      = settings.ORCL_DSN
        self._user     = settings.ORCL_USER
        self._password = settings.ORCL_PASSWORD

    @contextmanager
    def connection(self):
        """Context manager: apre e chiude la connessione Oracle."""
        import oracledb
        conn = oracledb.connect(
            user=self._user,
            password=self._password,
            dsn=self._dsn,
        )
        try:
            yield conn
        finally:
            conn.close()

    def fetch_order_lines(self, since: datetime | None = None) -> List[Dict[str, Any]]:
        """
        Estrae le righe ordine da ORDCL.

        ADATTARE: sostituire la query con quella reale sul vostro schema.
        La query deve restituire almeno i campi elencati nel mapping sottostante.

        Args:
            since: se valorizzato, estrae solo i record modificati dopo questa data.

        Returns:
            Lista di dizionari con le colonne estratte.
        """
        query = """
            SELECT
                oh.order_id,
                ol.order_line_id,
                c.ragione_sociale,
                c.customer_id,
                oh.data_ordcl,
                ol.commessa_id,
                ol.date_passaggio_magazzino,
                ol.date_fine_impegno_sl,
                ol.date_fine_impegno_commerciali,
                ol.semilavorati_presenti,
                ol.commerciali_presenti,
                sh.date_spedizione,
                sh.date_consegna,
                inv.anteprima_fattura_data
            FROM
                ordcl_order_headers  oh
                JOIN ordcl_order_lines    ol ON ol.order_id      = oh.order_id
                JOIN ordcl_customers      c  ON c.customer_id    = oh.customer_id
                LEFT JOIN ordcl_shipments sh ON sh.order_id      = oh.order_id
                LEFT JOIN ordcl_invoices  inv ON inv.order_id    = oh.order_id
            WHERE
                (:since IS NULL OR oh.last_modified >= :since)
        """
        with self.connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, {"since": since})
            cols = [d[0].lower() for d in cursor.description]
            return [dict(zip(cols, row)) for row in cursor.fetchall()]


# ─────────────────────────────────────────────────────────────────────────────
# Badge connector
# ─────────────────────────────────────────────────────────────────────────────

class BadgeConnector:
    """
    Wrapper per il sistema Badge.

    ADATTARE: implementare get_events() in base alla vostra sorgente Badge.
    Le implementazioni tipiche sono:
      - Query diretta al DB del sistema Badge
      - Chiamata a un'API REST
      - Lettura di un file di log/CSV
    """

    def get_events(self, since: datetime | None = None) -> List[Dict[str, Any]]:
        """
        Restituisce gli eventi Badge successivi a `since`.

        Ogni evento atteso ha questa struttura:
        {
            "order_id":       str,
            "order_line_id":  str,
            "event_type":     str,   # 'picking_start' | 'picking_end' | 'lavorazione_start'
                                     # 'lavorazione_end' | 'imballo'
            "event_ts":       datetime,
            "operatore":      str | None,
            "ubicazione":     str | None,
        }

        IMPLEMENTARE questo metodo con la logica reale.
        """
        raise NotImplementedError(
            "BadgeConnector.get_events() non implementato. "
            "Adattare alla sorgente Badge reale (DB / API / file)."
        )


# ─────────────────────────────────────────────────────────────────────────────
# Stub sicuro: usato quando ORCL/Badge non sono configurati
# ─────────────────────────────────────────────────────────────────────────────

class StubOracleConnector(OracleConnector):
    """Restituisce dati finti per sviluppo/test senza Oracle."""

    def fetch_order_lines(self, since=None):
        logger.warning("OracleConnector: modalità STUB — nessun dato reale.")
        return []


class StubBadgeConnector(BadgeConnector):
    """Non lancia eccezione, restituisce lista vuota."""

    def get_events(self, since=None):
        logger.warning("BadgeConnector: modalità STUB — nessun dato reale.")
        return []


def get_oracle_connector() -> OracleConnector:
    if settings.ORCL_DSN:
        return OracleConnector()
    logger.warning("ORCL_DSN non configurato: uso StubOracleConnector.")
    return StubOracleConnector()


def get_badge_connector() -> BadgeConnector:
    if settings.BADGE_ENABLED:
        return BadgeConnector()
    logger.warning("BADGE_ENABLED=false: uso StubBadgeConnector.")
    return StubBadgeConnector()
