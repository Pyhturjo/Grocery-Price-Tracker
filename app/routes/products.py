from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy import select

from app.database import Db
from app.models import Price, Product
from app.schemas import (
    Location,
    Offers,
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


def search_area(
    db: Db,
    near: Annotated[
        str | None, text(100, min_length=2), Query(description="Postcode or city")
    ] = None,
    radius_km: Annotated[float, Query(gt=0, le=100)] = 10,
) -> prices.Area | None:
    return prices.Area(find_center(db, near), radius_km) if near else None


SearchArea = Annotated[prices.Area | None, Depends(search_area)]


def location(area: prices.Area | None) -> Location | None:
    if area is None:
        return None
    return Location(name=area.center.name, district=area.center.district)


@router.get("", response_model=list[ProductOut])
def search_products(
    db: Db,
    search: Annotated[str, text(100), Query()],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
):
    # Leaves out products that are no longer on any receipt, such as fixed typos.
    on_a_receipt = select(Price.id).where(Price.product_id == Product.id).exists()
    query = (
        select(Product)
        .where(on_a_receipt, prices.matches_search(search))
        .order_by(Product.name, Product.id)
        .limit(limit)
    )
    return db.scalars(query).all()


@router.get("/offers", response_model=Offers)
def overview(
    db: Db,
    area: SearchArea,
    search: Annotated[str, text(100, min_length=0), Query()] = "",
    days: Days = 90,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
):
    """The cheapest offer for every product that matches the search."""
    offers = prices.product_overview(db, search, days, area, limit)
    return Offers(near=location(area), offers=offers)


@router.get("/{product_id}/history", response_model=PriceHistory)
def history(
    product_id: Id,
    db: Db,
    area: SearchArea,
    days: Days = 365,
    shop_id: Annotated[int | None, Query(ge=1, le=2**31 - 1)] = None,
):
    product = known_product(db, product_id)
    points = prices.price_history(db, product, days, shop_id, area)
    return PriceHistory(
        product=product,
        near=location(area),
        per=prices.BASE_UNITS[product.unit][0],
        points=points,
    )


@router.get("/{product_id}/cheapest", response_model=Offers)
def cheapest(product_id: Id, db: Db, area: SearchArea, days: Days = 90):
    product = known_product(db, product_id)
    offers = prices.cheapest_shops(db, product, days, area)
    return Offers(near=location(area), offers=offers)
