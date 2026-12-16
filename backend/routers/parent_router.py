from fastapi import APIRouter, Depends, Body
from sqlalchemy.orm import Session
from database import get_db
from controllers.parent_controller import (
    get_student_progress_report,
    get_parent_subscription_status,
    create_subscription_order,
    verify_subscription_payment,
)

router = APIRouter(prefix="/api/parents", tags=["Parents - Monitoring & Analytics"])


@router.get("/students/{student_id}/progress-report")
def get_child_progress_report(student_id: int, db: Session = Depends(get_db)):
    return get_student_progress_report(db, student_id)


@router.get("/{parent_id}/subscription/status")
def get_subscription_status(parent_id: int, db: Session = Depends(get_db)):
    return get_parent_subscription_status(db, parent_id)


@router.post("/{parent_id}/subscription/create-order")
def initiate_subscription_order(
    parent_id: int,
    payload: dict = Body(...),
    db: Session = Depends(get_db),
):
    plan_type = payload.get("plan_type", "MONTHLY")
    seats = payload.get("seats", 2)
    return create_subscription_order(db, parent_id, plan_type=plan_type, seats=seats)


@router.post("/{parent_id}/subscription/verify-payment")
def confirm_subscription_payment(
    parent_id: int,
    payload: dict = Body(...),
    db: Session = Depends(get_db),
):
    return verify_subscription_payment(db, parent_id, payload)