from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError

from app.database import Db
from app.models import Receipt
from app.schemas import ReceiptIn, ReceiptOut, ReceiptPatch
from app.services import receipts
from app.services.auth import CurrentUser

router = APIRouter(prefix="/receipts", tags=["receipts"])

ReceiptId = Annotated[int, Path(ge=1, le=2**31 - 1)]


def own_receipt(
    db: Db, user: CurrentUser, receipt_id: int, lock: bool = False
) -> Receipt:
    receipt = receipts.get_receipt(db, user.id, receipt_id, lock)
    if receipt is None:
        raise HTTPException(404, "Receipt not found")
    return receipt


@router.post("", status_code=201, response_model=ReceiptOut)
def add_receipt(data: ReceiptIn, db: Db, user: CurrentUser):
    return receipts.add_receipt(db, user.id, data)


@router.get("", response_model=list[ReceiptOut])
def my_receipts(
    db: Db,
    user: CurrentUser,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=1_000_000)] = 0,
):
    return receipts.list_receipts(db, user.id, limit, offset)


@router.get("/{receipt_id}", response_model=ReceiptOut)
def one_receipt(receipt_id: ReceiptId, db: Db, user: CurrentUser):
    return own_receipt(db, user, receipt_id)


@router.patch("/{receipt_id}", response_model=ReceiptOut)
def correct_receipt(
    receipt_id: ReceiptId, patch: ReceiptPatch, db: Db, user: CurrentUser
):
    receipt = own_receipt(db, user, receipt_id, lock=True)
    try:
        return receipts.correct_receipt(db, receipt, patch)
    except ValidationError as error:
        raise RequestValidationError(error.errors(include_url=False)) from None


@router.delete("/{receipt_id}", status_code=204)
def delete_receipt(receipt_id: ReceiptId, db: Db, user: CurrentUser):
    db.delete(own_receipt(db, user, receipt_id))
    db.commit()
