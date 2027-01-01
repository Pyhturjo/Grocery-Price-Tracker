from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models import Price, Product, Receipt, ReceiptStatus, Shop
from app.schemas import ItemIn, ProductIn, ReceiptIn, ReceiptPatch, ShopIn

WITH_DETAILS = (
    joinedload(Receipt.shop),
    selectinload(Receipt.items).joinedload(Price.product),
)


def find_or_add_shop(db: Session, data: ShopIn) -> Shop:
    db.execute(insert(Shop).values(**data.model_dump()).on_conflict_do_nothing())
    return db.scalars(
        select(Shop).where(
            func.lower(Shop.name) == func.lower(data.name),
            func.lower(Shop.street) == func.lower(data.street),
            Shop.postcode == data.postcode,
            func.lower(Shop.city) == func.lower(data.city),
        )
    ).one()


def find_or_add_product(db: Session, data: ProductIn) -> Product:
    db.execute(insert(Product).values(**data.model_dump()).on_conflict_do_nothing())
    return db.scalars(
        select(Product).where(
            func.lower(Product.name) == func.lower(data.name),
            func.lower(Product.brand) == func.lower(data.brand),
            Product.size == data.size,
            Product.unit == data.unit,
        )
    ).one()


def build_items(db: Session, items: list[ItemIn]) -> list[Price]:
    return [
        Price(
            kind=item.kind,
            product=find_or_add_product(db, item.product) if item.product else None,
            price=item.price,
            quantity=item.quantity,
        )
        for item in items
    ]


def add_receipt(db: Session, user_id: int, data: ReceiptIn) -> Receipt:
    receipt = Receipt(
        user_id=user_id,
        shop=find_or_add_shop(db, data.shop),
        date=data.date,
        total=data.total,
        status=ReceiptStatus.confirmed,
        items=build_items(db, data.items),
    )
    db.add(receipt)
    db.commit()
    return receipt


def get_receipt(
    db: Session, user_id: int, receipt_id: int, lock: bool = False
) -> Receipt | None:
    query = (
        select(Receipt)
        .where(Receipt.id == receipt_id, Receipt.user_id == user_id)
        .options(*WITH_DETAILS)
    )
    if lock:
        query = query.with_for_update(of=Receipt)
    return db.scalar(query)


def list_receipts(db: Session, user_id: int, limit: int, offset: int) -> list[Receipt]:
    query = (
        select(Receipt)
        .where(Receipt.user_id == user_id)
        .order_by(Receipt.date.desc(), Receipt.id.desc())
        .limit(limit)
        .offset(offset)
        .options(*WITH_DETAILS)
    )
    return list(db.scalars(query))


def correct_receipt(db: Session, receipt: Receipt, patch: ReceiptPatch) -> Receipt:
    """Checks the corrected receipt as a whole, so the total still has to match."""
    current = ReceiptIn.model_validate(receipt)
    changes = patch.model_dump(exclude_unset=True)
    data = ReceiptIn.model_validate(current.model_dump() | changes)

    receipt.date = data.date
    receipt.total = data.total
    if "shop" in changes:
        receipt.shop = find_or_add_shop(db, data.shop)
    if "items" in changes:
        receipt.items = build_items(db, data.items)
    db.commit()
    return receipt
