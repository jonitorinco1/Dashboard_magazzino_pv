from datetime import date
from typing import Optional, Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import asc, desc

from ..db.session import get_db
from ..models.order_status import OrderLineStatus, AdhocAudit
from ..schemas.order_status import (
    OrderLineStatusOut,
    OrderLineStatusDetail,
    AdhocAuditOut,
    AdhocPatch,
    PagedOrderStatus,
    ADHOC_FIELDS,
    SEMAFORO_VALUES,
    TIPO_IMBALLO_VALUES,
)

router = APIRouter(prefix="/orders", tags=["orders"])


# ---------------------------------------------------------------------------
# GET /api/orders/status
# Lista paginata con filtri e ordinamento
# ---------------------------------------------------------------------------
@router.get("/status", response_model=PagedOrderStatus)
def list_orders(
    # --- Filtri testo ---
    order_id:        Optional[str] = Query(None),
    customer_id:     Optional[str] = Query(None),
    ragione_sociale: Optional[str] = Query(None),
    commessa_id:     Optional[str] = Query(None),

    # --- Filtri enum ---
    semaforo: Optional[str] = Query(None, pattern="^[VGR]$"),

    # --- Filtri booleani ---
    programmazione_assemblaggio: Optional[bool] = Query(None),
    urgente:                     Optional[bool] = Query(None),
    manutenzione:                Optional[bool] = Query(None),
    status_pronto_attesa_imballo: Optional[bool] = Query(None),
    imballi_in_attesa_spedizione: Optional[bool] = Query(None),
    spedito_parziale:            Optional[bool] = Query(None),

    # --- Filtri date range ---
    date_passaggio_magazzino_from: Optional[date] = Query(None),
    date_passaggio_magazzino_to:   Optional[date] = Query(None),
    date_spedizione_from:          Optional[date] = Query(None),
    date_spedizione_to:            Optional[date] = Query(None),

    # --- Paginazione ---
    page:      int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),

    # --- Ordinamento ---
    sort_by:  str                    = Query("order_id"),
    sort_dir: Literal["asc", "desc"] = Query("asc"),

    db: Session = Depends(get_db),
):
    q = db.query(OrderLineStatus)

    # Filtri testo (case-insensitive LIKE)
    if order_id:
        q = q.filter(OrderLineStatus.order_id.ilike(f"%{order_id}%"))
    if customer_id:
        q = q.filter(OrderLineStatus.customer_id.ilike(f"%{customer_id}%"))
    if ragione_sociale:
        q = q.filter(OrderLineStatus.ragione_sociale.ilike(f"%{ragione_sociale}%"))
    if commessa_id:
        q = q.filter(OrderLineStatus.commessa_id.ilike(f"%{commessa_id}%"))

    # Filtri esatti
    if semaforo:
        q = q.filter(OrderLineStatus.semaforo == semaforo)
    if programmazione_assemblaggio is not None:
        q = q.filter(OrderLineStatus.programmazione_assemblaggio == programmazione_assemblaggio)
    if urgente is not None:
        q = q.filter(OrderLineStatus.urgente == urgente)
    if manutenzione is not None:
        q = q.filter(OrderLineStatus.manutenzione == manutenzione)
    if status_pronto_attesa_imballo is not None:
        q = q.filter(OrderLineStatus.status_pronto_attesa_imballo == status_pronto_attesa_imballo)
    if imballi_in_attesa_spedizione is not None:
        q = q.filter(OrderLineStatus.imballi_in_attesa_spedizione == imballi_in_attesa_spedizione)
    if spedito_parziale is not None:
        q = q.filter(OrderLineStatus.spedito_parziale == spedito_parziale)

    # Filtri date range
    if date_passaggio_magazzino_from:
        q = q.filter(OrderLineStatus.date_passaggio_magazzino >= date_passaggio_magazzino_from)
    if date_passaggio_magazzino_to:
        q = q.filter(OrderLineStatus.date_passaggio_magazzino <= date_passaggio_magazzino_to)
    if date_spedizione_from:
        q = q.filter(OrderLineStatus.date_spedizione >= date_spedizione_from)
    if date_spedizione_to:
        q = q.filter(OrderLineStatus.date_spedizione <= date_spedizione_to)

    # Ordinamento
    sort_col = getattr(OrderLineStatus, sort_by, OrderLineStatus.order_id)
    q = q.order_by(asc(sort_col) if sort_dir == "asc" else desc(sort_col))

    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    return PagedOrderStatus(
        total=total,
        page=page,
        page_size=page_size,
        items=items,
    )


# ---------------------------------------------------------------------------
# GET /api/orders/status/{order_id}/{order_line_id}
# Dettaglio singolo record + audit log
# ---------------------------------------------------------------------------
@router.get("/status/{order_id}/{order_line_id}", response_model=OrderLineStatusDetail)
def get_order_detail(
    order_id:      str,
    order_line_id: str,
    db: Session = Depends(get_db),
):
    record = db.query(OrderLineStatus).filter(
        OrderLineStatus.order_id == order_id,
        OrderLineStatus.order_line_id == order_line_id,
    ).first()

    if not record:
        raise HTTPException(status_code=404, detail="Record non trovato")

    audit = (
        db.query(AdhocAudit)
        .filter(
            AdhocAudit.order_id == order_id,
            AdhocAudit.order_line_id == order_line_id,
        )
        .order_by(desc(AdhocAudit.changed_at))
        .all()
    )

    result = OrderLineStatusDetail.model_validate(record)
    result.audit_log = [AdhocAuditOut.model_validate(a) for a in audit]
    return result


# ---------------------------------------------------------------------------
# POST /api/orders/status/{order_id}/{order_line_id}/adhoc
# Modifica campi adhoc con audit obbligatorio
# ---------------------------------------------------------------------------
@router.post("/status/{order_id}/{order_line_id}/adhoc", response_model=OrderLineStatusOut)
def patch_adhoc(
    order_id:      str,
    order_line_id: str,
    body: AdhocPatch,
    db: Session = Depends(get_db),
):
    record = db.query(OrderLineStatus).filter(
        OrderLineStatus.order_id == order_id,
        OrderLineStatus.order_line_id == order_line_id,
    ).first()

    if not record:
        raise HTTPException(status_code=404, detail="Record non trovato")

    # Validazioni di dominio
    if body.semaforo is not None and body.semaforo not in SEMAFORO_VALUES:
        raise HTTPException(status_code=422, detail=f"semaforo deve essere uno tra {SEMAFORO_VALUES}")
    if body.tipo_imballo is not None and body.tipo_imballo not in TIPO_IMBALLO_VALUES:
        raise HTTPException(status_code=422, detail=f"tipo_imballo deve essere uno tra {TIPO_IMBALLO_VALUES}")

    # Applica solo i campi presenti nel body (esclude None e changed_by)
    patches = body.model_dump(exclude={"changed_by"}, exclude_none=True)

    audit_entries = []
    for field, new_val in patches.items():
        if field not in ADHOC_FIELDS:
            continue
        old_val = getattr(record, field)
        if old_val == new_val:
            continue

        setattr(record, field, new_val)
        audit_entries.append(AdhocAudit(
            order_id=order_id,
            order_line_id=order_line_id,
            field_name=field,
            old_value=str(old_val) if old_val is not None else None,
            new_value=str(new_val) if new_val is not None else None,
            changed_by=body.changed_by,
        ))

    if audit_entries:
        db.add_all(audit_entries)

    db.commit()
    db.refresh(record)
    return record
