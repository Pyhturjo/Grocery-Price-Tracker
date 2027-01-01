from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import or_, select

from app.database import Db
from app.models import Price, Product
from app.schemas import ProductOut, text

router = APIRouter(prefix="/products", tags=["products"])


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
