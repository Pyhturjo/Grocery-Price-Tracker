import datetime as dt
from decimal import Decimal
from typing import Annotated, Self
from zoneinfo import ZoneInfo

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    model_validator,
)

from app.models import LineKind, ReceiptStatus, Unit, line_amount

GERMANY = ZoneInfo("Europe/Berlin")
NEGATIVE_KINDS = {LineKind.discount, LineKind.deposit_return, LineKind.item_return}
NEEDS_PRODUCT = {LineKind.product, LineKind.item_return}


def not_in_future(value: dt.date) -> dt.date:
    if value > dt.datetime.now(GERMANY).date():
        raise ValueError("date can't be in the future")
    return value


def text(max_length: int, min_length: int = 1):
    return StringConstraints(
        strip_whitespace=True,
        min_length=min_length,
        max_length=max_length,
        pattern=r"^[^\x00-\x1f]*$",
    )


Email = Annotated[EmailStr, AfterValidator(str.lower)]
Money = Annotated[Decimal, Field(max_digits=10, decimal_places=2)]
Amount = Annotated[Decimal, Field(gt=0, max_digits=10, decimal_places=3)]
PastDate = Annotated[dt.date, AfterValidator(not_in_future)]


class Signup(BaseModel):
    email: Email
    password: str = Field(min_length=10, max_length=128)


class Login(BaseModel):
    email: Email
    password: str = Field(max_length=128)


class DeleteAccount(BaseModel):
    password: str = Field(max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ShopIn(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: Annotated[str, text(100)]
    street: Annotated[str, text(150, min_length=0)] = ""
    postcode: Annotated[str, StringConstraints(pattern=r"^[0-9]{5}$")]
    city: Annotated[str, text(100)]


class ShopOut(ShopIn):
    id: int


class ProductIn(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: Annotated[str, text(150)]
    brand: Annotated[str, text(100, min_length=0)] = ""
    size: Amount
    unit: Unit


class ProductOut(ProductIn):
    id: int


class ItemIn(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    kind: LineKind = LineKind.product
    product: ProductIn | None = None
    price: Money
    quantity: Amount = Decimal(1)

    @model_validator(mode="after")
    def check_kind(self) -> Self:
        if self.kind in NEGATIVE_KINDS and self.price >= 0:
            raise ValueError(f"price of a {self.kind} line must be below 0")
        if self.kind not in NEGATIVE_KINDS and self.price <= 0:
            raise ValueError(f"price of a {self.kind} line must be above 0")
        if self.kind in NEEDS_PRODUCT and self.product is None:
            raise ValueError(f"a {self.kind} line needs a product")
        return self


class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: LineKind
    product: ProductOut | None
    price: Decimal
    quantity: Decimal
    amount: Decimal


class ReceiptIn(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    shop: ShopIn
    date: PastDate
    total: Money
    items: list[ItemIn] = Field(min_length=1, max_length=300)

    @model_validator(mode="after")
    def check_total(self) -> Self:
        added = sum(line_amount(item.price, item.quantity) for item in self.items)
        if added != self.total:
            raise ValueError(f"items add up to {added}, but the total is {self.total}")
        return self


class ReceiptPatch(BaseModel):
    """Only the fields that change. Items are replaced as a whole."""

    shop: ShopIn | None = None
    date: PastDate | None = None
    total: Money | None = None
    items: list[ItemIn] | None = None


class ReceiptOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    shop: ShopOut
    date: dt.date
    total: Decimal
    status: ReceiptStatus
    items: list[ItemOut]


class Location(BaseModel):
    name: str
    district: str


class HistoryPoint(BaseModel):
    date: dt.date
    shop: ShopOut
    size: Decimal
    unit: Unit
    price: Decimal
    unit_price: Decimal


class PriceHistory(BaseModel):
    product: ProductOut
    near: Location | None
    per: Unit
    points: list[HistoryPoint]


class Offer(BaseModel):
    shop: ShopOut
    distance_km: float | None
    product: ProductOut
    price: Decimal
    unit_price: Decimal
    per: Unit
    date: dt.date


class Offers(BaseModel):
    near: Location | None
    offers: list[Offer]
