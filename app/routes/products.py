from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query
from sqlalchemy import or_, select

from app.database import Db
from app.models import Price, Product
from app.schemas import (
    CheapestShops,
    Location,
    PriceHistory,
    ProductOut,
    text,
)
from app.services import places, prices

router = APIRouter(prefix="/products", tags=["products"])

Id = Annotated[int, Path(ge=1, le=2**31 - 1)]
Days = Annotated[int, Query(ge=1, le=3650, description="How far to look back")]


def known_product(db: Db, product_id: int) -> Product:
    product = prices.get_product(db, product_id)
    if product is None:
        raise HTTPException(404, "Product not found")
    return product


def find_center(db: Db, near: str) -> places.Center:
    try:
        return places.find_center(db, near)
    except places.UnknownPlace:
        raise HTTPException(404, f"No place in Germany found for {near}") from None
    except places.SeveralPlaces as error:
        choices = [
            {"postcode": p.postcode, "name": p.name, "district": p.district}
            for p in error.choices[:20]
        ]
        message = "Several places have this name, please use a postcode"
        raise HTTPException(409, {"message": message, "choices": choices}) from None


@router.get("", response_model=list[ProductOut])
def search_products(
    db: Db,
    search: Annotated[str, text(100), Query()],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
):
    # Leaves out products that are no longer on any receipt, such as fixed typos.
    query = select(Product).where(
        select(Price.id).where(Price.product_id == Product.id).exists()
    )
    for word in search.split():
        query = query.where(
            or_(
                Product.name.icontains(word, autoescape=True),
                Product.brand.icontains(word, autoescape=True),
            )
        )
    return db.scalars(query.order_by(Product.name, Product.id).limit(limit)).all()


@router.get("/{product_id}/history", response_model=PriceHistory)
def history(
    product_id: Id,
    db: Db,
    days: Days = 365,
    shop_id: Annotated[int | None, Query(ge=1, le=2**31 - 1)] = None,
):
    product = known_product(db, product_id)
    points = prices.price_history(db, product, days, shop_id)
    return {"product": product, "points": points}


@router.get("/{product_id}/cheapest", response_model=CheapestShops)
def cheapest(
    product_id: Id,
    db: Db,
    near: Annotated[
        str | None, text(100, min_length=2), Query(description="Postcode or city")
    ] = None,
    radius_km: Annotated[float, Query(gt=0, le=100)] = 10,
    days: Days = 90,
):
    product = known_product(db, product_id)
    center = find_center(db, near) if near else None
    offers = prices.cheapest_shops(db, product, days, center, radius_km)
    location = Location(name=center.name, district=center.district) if center else None
    return {"near": location, "offers": offers}
