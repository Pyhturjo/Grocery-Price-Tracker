import datetime as dt
from decimal import Decimal

import pytest

from app.models import Unit
from app.schemas import GERMANY
from app.services.prices import unit_price

BERLIN = ("10827", "Berlin")
POTSDAM = ("14467", "Potsdam")
MUNICH = ("80331", "München")


@pytest.fixture
def buy(anna):
    """Adds a receipt with one product and returns the product's id."""

    def _buy(
        price, size="1", unit="kg", shop="Rewe", place=BERLIN, days_ago=0, user=anna
    ):
        date = dt.datetime.now(GERMANY).date() - dt.timedelta(days=days_ago)
        product = {"name": "Basmatireis", "size": size, "unit": unit}
        response = user.post(
            "/receipts",
            json={
                "shop": {"name": shop, "postcode": place[0], "city": place[1]},
                "date": str(date),
                "total": price,
                "items": [{"product": product, "price": price}],
            },
        )
        return response.raise_for_status().json()["items"][0]["product"]["id"]

    return _buy


def cheapest(client, product_id, **params):
    response = client.get(f"/products/{product_id}/cheapest", params=params)
    return response.raise_for_status().json()


def shops(result):
    return [offer["shop"]["name"] for offer in result["offers"]]


@pytest.mark.parametrize(
    "price, size, unit, expected",
    [
        ("2.00", "500", Unit.g, "4.00"),
        ("3.50", "1", Unit.kg, "3.50"),
        ("0.99", "330", Unit.ml, "3.00"),
        ("2.40", "10", Unit.piece, "0.24"),
    ],
)
def test_unit_price(price, size, unit, expected):
    assert unit_price(Decimal(price), Decimal(size), unit) == Decimal(expected)


def test_one_kilo_for_3_50_beats_500_grams_for_2_00(client, buy):
    small = buy("2.00", size="500", unit="g", shop="Edeka")
    buy("3.50", shop="Rewe")
    offers = cheapest(client, small)["offers"]
    assert [(o["shop"]["name"], o["unit_price"], o["per"]) for o in offers] == [
        ("Rewe", "3.50", "kg"),
        ("Edeka", "4.00", "kg"),
    ]


def test_a_shop_appears_once_with_its_best_size(client, buy):
    product = buy("2.00", size="500", unit="g")
    buy("3.50")
    offers = cheapest(client, product)["offers"]
    assert [offer["price"] for offer in offers] == ["3.50"]


def test_newest_price_counts(client, buy):
    product = buy("1.99", days_ago=10)
    buy("2.99", days_ago=1)
    assert cheapest(client, product)["offers"][0]["price"] == "2.99"


def test_old_prices_are_left_out(client, buy):
    product = buy("1.99", days_ago=91)
    assert cheapest(client, product)["offers"] == []
    assert shops(cheapest(client, product, days=120)) == ["Rewe"]


def test_only_shops_inside_the_radius(client, buy):
    product = buy("2.99", shop="Rewe", place=BERLIN)
    buy("2.49", shop="Lidl", place=POTSDAM)
    buy("1.99", shop="Aldi", place=MUNICH)

    assert shops(cheapest(client, product)) == ["Aldi", "Lidl", "Rewe"]
    assert shops(cheapest(client, product, near="10827")) == ["Rewe"]

    result = cheapest(client, product, near="berlin", radius_km=40)
    assert result["near"]["name"] == "Berlin"
    assert shops(result) == ["Lidl", "Rewe"]
    assert 20 < result["offers"][0]["distance_km"] < 35


def test_same_price_shows_the_closer_shop_first(client, buy):
    product = buy("2.49", shop="Lidl", place=POTSDAM)
    buy("2.49", shop="Rewe", place=BERLIN)
    result = cheapest(client, product, near="10827", radius_km=40)
    assert shops(result) == ["Rewe", "Lidl"]


def test_unclear_and_unknown_places(client, buy):
    url = f"/products/{buy('2.49')}/cheapest"
    unclear = client.get(url, params={"near": "Neustadt"})
    assert unclear.status_code == 409
    assert len(unclear.json()["detail"]["choices"]) > 1
    for near in ("Atlantis", "00000", "%%"):
        assert client.get(url, params={"near": near}).status_code == 404


def test_discounts_and_returns_do_not_change_the_price(anna, buy):
    product = buy("2.99")
    rice = {"name": "Basmatireis", "size": "1", "unit": "kg"}
    receipt = anna.get("/receipts").json()[0]
    items = [
        {"product": rice, "price": "2.99", "quantity": "2"},
        {"kind": "discount", "product": rice, "price": "-1.00"},
        {"kind": "item_return", "product": rice, "price": "-2.99"},
    ]
    change = {"items": items, "total": "1.99"}
    anna.patch(f"/receipts/{receipt['id']}", json=change).raise_for_status()

    points = anna.get(f"/products/{product}/history").json()["points"]
    assert [point["price"] for point in points] == ["2.99"]
    assert cheapest(anna, product)["offers"][0]["price"] == "2.99"


def test_history_is_in_date_order(client, buy):
    product = buy("2.79", days_ago=1)
    buy("2.49", days_ago=30)
    buy("2.59", days_ago=20, shop="Lidl")
    buy("1.99", days_ago=400)

    url = f"/products/{product}/history"
    body = client.get(url).json()
    assert [point["price"] for point in body["points"]] == ["2.49", "2.59", "2.79"]

    lidl = body["points"][1]["shop"]["id"]
    points = client.get(url, params={"shop_id": lidl}).json()["points"]
    assert [point["price"] for point in points] == ["2.59"]


def test_history_compares_all_sizes(client, buy):
    product = buy("3.50", days_ago=2)
    buy("2.00", size="500", unit="g")
    body = client.get(f"/products/{product}/history").json()
    assert body["per"] == "kg"
    assert [point["unit_price"] for point in body["points"]] == ["3.50", "4.00"]


def test_history_does_not_reveal_buyers(client, ben, buy):
    product = buy("2.49")
    buy("2.49", user=ben)
    points = client.get(f"/products/{product}/history").json()["points"]
    assert len(points) == 1
    assert set(points[0]) == {
        "date",
        "shop",
        "size",
        "unit",
        "price",
        "unit_price",
    }


def test_unknown_product(client):
    assert client.get("/products/1/history").status_code == 404
    assert client.get("/products/1/cheapest").status_code == 404


def test_overview_shows_every_product_once(client, anna, buy, receipt):
    buy("2.00", size="500", unit="g", shop="Edeka")
    buy("3.50", shop="Rewe")
    receipt["date"] = str(dt.datetime.now(GERMANY).date())
    anna.post("/receipts", json=receipt).raise_for_status()

    def overview(**params):
        body = client.get("/products/offers", params=params).raise_for_status().json()
        return [(o["product"]["name"], o["unit_price"]) for o in body["offers"]]

    assert overview() == [("Basmatireis", "3.50"), ("Vollmilch", "1.49")]
    assert overview(search="reis") == [("Basmatireis", "3.50")]
    assert overview(near="80331") == []


def test_history_near_a_place(client, buy):
    product = buy("2.99", place=BERLIN)
    buy("1.99", place=MUNICH)
    url = f"/products/{product}/history"
    body = client.get(url, params={"near": "10827 Berlin"}).json()
    assert body["near"]["name"] == "Berlin"
    assert [point["price"] for point in body["points"]] == ["2.99"]
