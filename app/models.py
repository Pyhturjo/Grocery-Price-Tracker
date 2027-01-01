import datetime as dt
import enum
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    MetaData,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

CENT = Decimal("0.01")


class Base(DeclarativeBase):
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_name)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


class Unit(enum.StrEnum):
    g = "g"
    kg = "kg"
    ml = "ml"
    l = "l"  # noqa: E741
    piece = "piece"


class ReceiptStatus(enum.StrEnum):
    draft = "draft"
    confirmed = "confirmed"


class LineKind(enum.StrEnum):
    product = "product"
    discount = "discount"
    deposit = "deposit"
    deposit_return = "deposit_return"
    item_return = "item_return"


def text_enum(cls: type[enum.StrEnum], name: str) -> Enum:
    return Enum(cls, name=name, native_enum=False, length=20, create_constraint=True)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Shop(Base):
    __tablename__ = "shops"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    street: Mapped[str] = mapped_column(String(150))
    postcode: Mapped[str] = mapped_column(String(5), index=True)
    city: Mapped[str] = mapped_column(String(100))


Index(
    "uq_shops_address",
    func.lower(Shop.name),
    func.lower(Shop.street),
    Shop.postcode,
    func.lower(Shop.city),
    unique=True,
)


class Place(Base):
    """A German town or village. Big cities have one row for every postcode."""

    __tablename__ = "places"

    id: Mapped[int] = mapped_column(primary_key=True)
    postcode: Mapped[str] = mapped_column(String(5), index=True)
    name: Mapped[str] = mapped_column(String(100))
    district: Mapped[str] = mapped_column(String(100))
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (CheckConstraint("size > 0", name="size_positive"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150))
    brand: Mapped[str] = mapped_column(String(100))
    size: Mapped[Decimal] = mapped_column(Numeric(10, 3))
    unit: Mapped[Unit] = mapped_column(text_enum(Unit, "unit"))


Index(
    "uq_products_identity",
    func.lower(Product.name),
    func.lower(Product.brand),
    Product.size,
    Product.unit,
    unique=True,
)


class Receipt(Base):
    __tablename__ = "receipts"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    shop_id: Mapped[int] = mapped_column(ForeignKey("shops.id"), index=True)
    date: Mapped[dt.date]
    total: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    status: Mapped[ReceiptStatus] = mapped_column(text_enum(ReceiptStatus, "status"))

    shop: Mapped[Shop] = relationship()
    items: Mapped[list["Price"]] = relationship(
        back_populates="receipt",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Price.id",
    )


class Price(Base):
    """One line on a receipt. Discounts and returns have a negative price."""

    __tablename__ = "prices"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint(
            "(kind IN ('product', 'deposit') AND price > 0) OR "
            "(kind IN ('discount', 'deposit_return', 'item_return') AND price < 0)",
            name="price_sign",
        ),
        CheckConstraint(
            "kind NOT IN ('product', 'item_return') OR product_id IS NOT NULL",
            name="product_present",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    receipt_id: Mapped[int] = mapped_column(
        ForeignKey("receipts.id", ondelete="CASCADE"), index=True
    )
    product_id: Mapped[int | None] = mapped_column(
        ForeignKey("products.id"), index=True
    )
    kind: Mapped[LineKind] = mapped_column(text_enum(LineKind, "kind"))
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    quantity: Mapped[Decimal] = mapped_column(Numeric(10, 3))

    receipt: Mapped[Receipt] = relationship(back_populates="items")
    product: Mapped[Product | None] = relationship()

    @property
    def amount(self) -> Decimal:
        return line_amount(self.price, self.quantity)


class Alias(Base):
    """The name a shop prints on its receipts for a product."""

    __tablename__ = "aliases"
    __table_args__ = (UniqueConstraint("shop_id", "receipt_name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    shop_id: Mapped[int] = mapped_column(ForeignKey("shops.id", ondelete="CASCADE"))
    receipt_name: Mapped[str] = mapped_column(String(150))


def line_amount(price: Decimal, quantity: Decimal) -> Decimal:
    return (price * quantity).quantize(CENT, ROUND_HALF_UP)
