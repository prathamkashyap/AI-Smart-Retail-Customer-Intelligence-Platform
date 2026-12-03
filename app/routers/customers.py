from __future__ import annotations

from datetime import UTC

from fastapi import APIRouter, Depends, Header
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import Customer, CustomerVisit, canonical_payload_hash, get_db, utc_now
from app.errors import ApiError
from app.models.schemas import CheckInRequest, CheckInResponse, CustomerCreateRequest, CustomerResponse
from app.security import require_operator

router = APIRouter(prefix="/customers", tags=["Operator Customer Intelligence"], dependencies=[Depends(require_operator)])


@router.post("", response_model=CustomerResponse, status_code=201, summary="Create a voluntary loyalty customer")
def create_customer(payload: CustomerCreateRequest, db: Session = Depends(get_db)) -> CustomerResponse:
    customer = Customer(customer_code=payload.customer_code, name=payload.name.strip(), source="operator")
    db.add(customer)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ApiError(409, "customer_code_exists", "A customer with this code already exists.") from exc
    db.refresh(customer)
    return CustomerResponse(customer_code=customer.customer_code, name=customer.name, created_at=customer.created_at)


@router.post("/{customer_code}/check-ins", response_model=CheckInResponse, status_code=201, summary="Record an operator-verified loyalty check-in")
def create_check_in(
    customer_code: str,
    payload: CheckInRequest,
    idempotency_key: str = Header(min_length=8, max_length=128, alias="Idempotency-Key"),
    db: Session = Depends(get_db),
) -> CheckInResponse:
    customer = db.query(Customer).filter(Customer.customer_code == customer_code).one_or_none()
    if customer is None:
        raise ApiError(404, "customer_not_found", "No customer exists for this code.")
    occurred_at = payload.occurred_at or utc_now()
    if occurred_at.tzinfo is None:
        raise ApiError(422, "timezone_required", "occurred_at must include a UTC offset.")
    occurred_at = occurred_at.astimezone(UTC)
    fingerprint = canonical_payload_hash({"customer_code": customer_code, "occurred_at": occurred_at.isoformat()})
    existing = db.query(CustomerVisit).filter(CustomerVisit.idempotency_key == idempotency_key).one_or_none()
    if existing is not None:
        if existing.payload_hash != fingerprint:
            raise ApiError(409, "idempotency_conflict", "Idempotency key was already used with another payload.")
        return CheckInResponse(id=existing.id, customer_code=existing.customer_code, occurred_at=existing.visit_time, idempotent_replay=True)

    visit = CustomerVisit(
        customer_id=customer.id,
        customer_code=customer.customer_code,
        visit_time=occurred_at,
        confidence=1.0,
        status="Known",
        source="operator_check_in",
        idempotency_key=idempotency_key,
        payload_hash=fingerprint,
    )
    db.add(visit)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        existing = db.query(CustomerVisit).filter(CustomerVisit.idempotency_key == idempotency_key).one_or_none()
        if existing is not None and existing.payload_hash == fingerprint:
            return CheckInResponse(id=existing.id, customer_code=existing.customer_code, occurred_at=existing.visit_time, idempotent_replay=True)
        raise ApiError(409, "idempotency_conflict", "Idempotency key could not be accepted.") from exc
    db.refresh(visit)
    return CheckInResponse(id=visit.id, customer_code=visit.customer_code, occurred_at=visit.visit_time, idempotent_replay=False)
