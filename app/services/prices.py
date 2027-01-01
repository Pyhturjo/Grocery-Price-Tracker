import datetime as dt
from collections.abc import Callable, Hashable
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import ColumnElement, and_, func, literal, or_, select, true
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


def to_cents(price: Decimal) -> Decimal:
    return price.quantize(CENT, ROUND_HALF_UP)


def days_ago(days: int) -> dt.date:
    return dt.datetime.now(GERMANY).date() - dt.timedelta(days=days)


def get_product(db: Session, product_id: int) -> Product | None:
    """Only finds products that are on at least one receipt."""
    on_a_receipt = select(Price.id).where(Price.product_id == Product.id).exists()
    return db.scalar(select(Product).where(Product.id == product_id, on_a_receipt))


def matches_search(search: str) -> ColumnElement[bool]:
    """Every word has to be in the name or the brand."""
    return and_(
        true(),
        *(
            or_(
                Product.name.icontains(word, autoescape=True),
                Product.brand.icontains(word, autoescape=True),
            )
            for word in search.split()
        ),
    )


def any_size_of(product: Product) -> ColumnElement[bool]:
    base_unit = BASE_UNITS[product.unit][0]
    return and_(
        func.lower(Product.name) == func.lower(product.name),
        func.lower(Product.brand) == func.lower(product.brand),
        Product.unit.in_(u for u, (base, _) in BASE_UNITS.items() if base == base_unit),
    )


@dataclass
class Area:
    center: Center
    radius_km: float


def price_history(
    db: Session,
    product: Product,
    days: int,
    shop_id: int | None,
    area: Area | None,
) -> list[HistoryPoint]:
    """Every price paid for the product, in all sizes."""
    query = (
        select(Receipt.date, Price.price, Shop, Product.size, Product.unit)
        .select_from(Price)
        .join(Price.product)
        .join(Price.receipt)
        .join(Receipt.shop)
        .where(
            any_size_of(product),
            Price.kind == LineKind.product,
            Receipt.status == ReceiptStatus.confirmed,
            Receipt.date >= days_ago(days),
        )
        # The same price on the same day counts once, however many people paid it.
        .distinct()
        .order_by(Receipt.date, Shop.id, Price.price, Product.size, Product.unit)
    )
    if shop_id is not None:
        query = query.where(Shop.id == shop_id)
    if area:
        points = postcode_centers()
        query = query.join(points, points.c.postcode == Shop.postcode).where(
            distance_km(area.center, points) <= area.radius_km
        )
    return [
        HistoryPoint(
            date=row.date,
            shop=row.Shop,
            size=row.size,
            unit=row.unit,
            price=row.price,
            unit_price=to_cents(unit_price(row.price, row.size, row.unit)),
        )
        for row in db.execute(query)
    ]


def newest_offers(
    db: Session, products: ColumnElement[bool], days: int, area: Area | None
) -> list[Offer]:
    """Each shop's newest price for each of the products, lowest unit price first.

    Coupons and other discounts are left out, because the next customer may not get
    them.
    """
    points = postcode_centers()
    distance = distance_km(area.center, points) if area else literal(None)
    query = (
        select(Shop, Product, Price.price, Receipt.date, distance.label("distance_km"))
        .select_from(Price)
        .join(Price.product)
        .join(Price.receipt)
        .join(Receipt.shop)
        .where(
            products,
            Price.kind == LineKind.product,
            Receipt.status == ReceiptStatus.confirmed,
            Receipt.date >= days_ago(days),
        )
        .ext(distinct_on(Shop.id, Product.id))
        .order_by(Shop.id, Product.id, Receipt.date.desc(), Price.price)
    )
    if area:
        query = query.join(points, points.c.postcode == Shop.postcode).where(
            distance <= area.radius_km
        )

    def rank(row) -> tuple[Decimal, float]:
        exact = unit_price(row.price, row.Product.size, row.Product.unit)
        return exact, row.distance_km or 0

    return [
        Offer(
            shop=row.Shop,
            distance_km=None if row.distance_km is None else round(row.distance_km, 1),
            product=row.Product,
            price=row.price,
            unit_price=to_cents(rank(row)[0]),
            per=BASE_UNITS[row.Product.unit][0],
            date=row.date,
        )
        for row in sorted(db.execute(query), key=rank)
    ]


def first_of_each(offers: list[Offer], key: Callable[[Offer], Hashable]) -> list[Offer]:
    best: dict[Hashable, Offer] = {}
    for offer in offers:
        best.setdefault(key(offer), offer)
    return list(best.values())


def cheapest_shops(
    db: Session, product: Product, days: int, area: Area | None
) -> list[Offer]:
    """The best offer of every shop, comparing all sizes of the product."""
    offers = newest_offers(db, any_size_of(product), days, area)
    return first_of_each(offers, lambda offer: offer.shop.id)


def product_overview(
    db: Session, search: str, days: int, area: Area | None, limit: int
) -> list[Offer]:
    """The cheapest offer for every product, in alphabetical order."""

    def name(offer: Offer) -> tuple[str, str, Unit]:
        return offer.product.name.lower(), offer.product.brand.lower(), offer.per

    offers = newest_offers(db, matches_search(search), days, area)
    return sorted(first_of_each(offers, name), key=name)[:limit]
