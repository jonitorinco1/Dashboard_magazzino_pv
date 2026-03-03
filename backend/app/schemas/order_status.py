from __future__ import annotations
from datetime import date, datetime
from typing import Optional, List
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Output: riga singola (usata nella lista)
# ---------------------------------------------------------------------------
class OrderLineStatusOut(BaseModel):
    # Identificativi
    order_id:       str
    order_line_id:  str

    # Cliente
    ragione_sociale: Optional[str] = None
    customer_id:     Optional[str] = None

    # Ordine
    data_ordcl: Optional[date] = None
    semaforo:   Optional[str]  = None   # 'V', 'G', 'R'

    # Magazzino
    date_passaggio_magazzino: Optional[date] = None
    week_passaggio_ordine:    Optional[int]  = None

    # Produzione / Flag
    programmazione_assemblaggio: Optional[bool] = None
    urgente:                     Optional[bool] = None
    manutenzione:                Optional[bool] = None
    tipologia_flag:              Optional[bool] = None
    note:                        Optional[str]  = None

    # Contenuto
    semilavorati_presenti:  Optional[bool] = None
    commerciali_presenti:   Optional[bool] = None

    # Impegni
    date_fine_impegno_sl:           Optional[date] = None
    date_fine_impegno_commerciali:  Optional[date] = None

    # Commessa / Spedizione
    commessa_id:          Optional[str] = None
    tipologia_spedizione: Optional[str] = None

    # Picking
    date_in_picking:      Optional[datetime] = None
    week_picking:         Optional[int]      = None
    date_fine_picking:    Optional[datetime] = None
    operatore_picking:    Optional[str]      = None
    ubicazione_prelevati: Optional[str]      = None

    # Lavorazioni
    date_inizio_lavorazione_o_chk:     Optional[datetime] = None
    date_consuntivo_lavorazione_o_chk: Optional[datetime] = None

    # Imballo
    imballato:                    Optional[bool]     = None
    date_imballo:                 Optional[datetime] = None
    week_imballo:                 Optional[int]      = None
    tipo_imballo:                 Optional[str]      = None
    status_pronto_attesa_imballo: Optional[bool]     = None
    imballi_in_attesa_spedizione: Optional[bool]     = None

    # Spedizione
    date_spedizione:  Optional[datetime] = None
    week_spedizione:  Optional[int]      = None
    date_consegna:    Optional[date]     = None
    spedito_parziale: Optional[bool]     = None

    # Fattura
    anteprima_fattura_data: Optional[date] = None

    # Metadati
    last_sync_orcl:  Optional[datetime] = None
    last_sync_badge: Optional[datetime] = None
    updated_at:      Optional[datetime] = None

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Output audit log
# ---------------------------------------------------------------------------
class AdhocAuditOut(BaseModel):
    id:            int
    field_name:    str
    old_value:     Optional[str] = None
    new_value:     Optional[str] = None
    changed_by:    str
    changed_at:    datetime

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Output: dettaglio singolo record (include audit)
# ---------------------------------------------------------------------------
class OrderLineStatusDetail(OrderLineStatusOut):
    audit_log: List[AdhocAuditOut] = []


# ---------------------------------------------------------------------------
# Lista paginata
# ---------------------------------------------------------------------------
class PagedOrderStatus(BaseModel):
    total:    int
    page:     int
    page_size: int
    items:    List[OrderLineStatusOut]


# ---------------------------------------------------------------------------
# Input: PATCH campi adhoc
# ---------------------------------------------------------------------------
ADHOC_FIELDS = {
    "note",
    "programmazione_assemblaggio",
    "urgente",
    "manutenzione",
    "tipologia_flag",
    "semaforo",
    "tipo_imballo",
    "tipologia_spedizione",
    "commessa_id",
    "status_pronto_attesa_imballo",
    "imballi_in_attesa_spedizione",
    "spedito_parziale",
    "date_fine_impegno_sl",
    "date_fine_impegno_commerciali",
    "anteprima_fattura_data",
}

SEMAFORO_VALUES = {"V", "G", "R"}
TIPO_IMBALLO_VALUES = {"Bancale+scatola", "Solo scatola", "Cassa", "Montato c-cliente"}


class AdhocPatch(BaseModel):
    changed_by: str = Field(..., min_length=1, max_length=100)

    # Tutti i campi modificabili — None = non modificare
    note:                        Optional[str]  = None
    programmazione_assemblaggio: Optional[bool] = None
    urgente:                     Optional[bool] = None
    manutenzione:                Optional[bool] = None
    tipologia_flag:              Optional[bool] = None
    semaforo:                    Optional[str]  = None
    tipo_imballo:                Optional[str]  = None
    tipologia_spedizione:        Optional[str]  = None
    commessa_id:                 Optional[str]  = None
    status_pronto_attesa_imballo: Optional[bool] = None
    imballi_in_attesa_spedizione: Optional[bool] = None
    spedito_parziale:            Optional[bool] = None
    date_fine_impegno_sl:        Optional[date] = None
    date_fine_impegno_commerciali: Optional[date] = None
    anteprima_fattura_data:      Optional[date] = None
