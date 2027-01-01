import datetime as dt
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import func, literal, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session

from app.models import (
    CENT,
    LineKind,
    Price,
    Product,
    Receipt,
    ReceiptStatus,
    Shop,
    Unit,
)
from app.schemas import GERMANY, HistoryPoint, Offer
from app.services.places import Center, distance_km, postcode_centers

# Prices are compared per kg, litre or piece.
BASE_UNITS = {
    Unit.g: (Unit.kg, Decimal(1000)),
    Unit.kg: (Unit.kg, Decimal(1)),
    Unit.ml: (Unit.l, Decimal(1000)),
    Unit.l: (Unit.l, Decimal(1)),
    Unit.piece: (Unit.piece, Decimal(1)),
}


def unit_price(price: Decimal, size: Decimal, unit: Unit) -> Decimal:
    return price * BASE_UNITS[unit][1] / size


def days_ago(days: int) -> dt.date:
    return dt.datetime.now(GERMANY).date() - dt.timedelta(days=days)


def get_product(db: Session, product_id: int) -> Product | None:
    """Only finds products that are on at least one receipt."""
    on_a_receipt = select(Price.id).where(Price.product_id == Product.id).exists()
    return db.scalar(select(Product).where(Product.id == product_id, on_a_receipt))


def price_history(
    db: Session, product: Product, days: int, shop_id: int | None
) -> list[HistoryPoint]:
    query = (
        select(Receipt.date, Price.price, Shop)
        .select_from(Price)
        .join(Price.receipt)
        .join(Receipt.shop)
        .where(
            Price.product_id == product.id,
            Price.kind == LineKind.product,
            Receipt.status == ReceiptStatus.confirmed,
            Receipt.date >= days_ago(days),
        )
        # The same price on the same day counts once, however many people paid it.
        .distinct()
        .order_by(Receipt.date, Shop.id, Price.price)
    )
    if shop_id is not None:
        query = query.where(Shop.id == shop_id)
    return [
        HistoryPoint(date=row.date, price=row.price, shop=row.Shop)
        for row in db.execute(query)
    ]


def cheapest_shops(
    db: Session,
    product: Product,
    days: int,
    center: Center | None,
    radius_km: float,
) -> list[Offer]:
    """The best offer of every shop, cheapest first.

    Compares all sizes of the product and uses each shop's newest price. Coupons and
    other discounts are left out, because the next customer may not get them.
    """
    base_unit = BASE_UNITS[product.unit][0]
    same_measure = [unit for unit, (base, _) in BASE_UNITS.items() if base == base_unit]
    points = postcode_centers()
    distance = distance_km(center, points) if center else literal(None)

    query = (
        select(Shop, Product, Price.price, Receipt.date, distance.label("distance_km"))
        .select_from(Price)
        .join(Price.product)
        .join(Price.receipt)
        .join(Receipt.shop)
        .where(
            func.lower(Product.name) == func.lower(product.name),
            func.lower(Product.brand) == func.lower(product.brand),
            Product.unit.in_(same_measure),
            Price.kind == LineKind.product,
            Receipt.status == ReceiptStatus.confirmed,
            Receipt.date >= days_ago(days),
        )
        .ext(distinct_on(Shop.id, Product.id))
        .order_by(Shop.id, Product.id, Receipt.date.desc(), Price.price)
    )
    if center:
        query = query.join(points, points.c.postcode == Shop.postcode).where(
            distance <= radius_km
        )

    best = {}
    for row in db.execute(query):
        exact = unit_price(row.price, row.Product.size, row.Product.unit)
        if row.Shop.id not in best or exact < best[row.Shop.id][0]:
            best[row.Shop.id] = (exact, row)

    ranked = sorted(
        best.values(), key=lambda offer: (offer[0], offer[1].distance_km or 0)
    )
    return [
        Offer(
            shop=row.Shop,
            distance_km=None if row.distance_km is None else round(row.distance_km, 1),
            product=row.Product,
            price=row.price,
            unit_price=exact.quantize(CENT, ROUND_HALF_UP),
            per=base_unit,
            date=row.date,
        )
        for exact, row in ranked
    ]
