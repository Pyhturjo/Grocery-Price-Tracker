import datetime as dt

import pytest

from app.schemas import GERMANY

WATER = {"name": "Mineralwasser", "size": "1.5", "unit": "l"}


def test_add_and_read_receipt(anna, receipt):
    created = anna.post("/receipts", json=receipt)
    assert created.status_code == 201
    body = created.json()
    assert body["shop"]["city"] == "Berlin"
    assert body["total"] == "4.47"
    assert body["items"][0]["amount"] == "4.47"
    assert body["status"] == "confirmed"

    assert anna.get(f"/receipts/{body['id']}").json()["id"] == body["id"]
    assert [r["id"] for r in anna.get("/receipts").json()] == [body["id"]]


def test_deposit_discount_and_returns(anna, receipt):
    receipt["items"] = [
        {"product": WATER, "price": "0.79", "quantity": "6"},
        {"kind": "deposit", "price": "0.25", "quantity": "6"},
        {"kind": "discount", "product": WATER, "price": "-0.50"},
        {"kind": "deposit_return", "price": "-0.25", "quantity": "10"},
        {"kind": "item_return", "product": WATER, "price": "-0.79"},
    ]
    receipt["total"] = "2.45"
    response = anna.post("/receipts", json=receipt)
    assert response.status_code == 201
    assert [item["amount"] for item in response.json()["items"]] == [
        "4.74",
        "1.50",
        "-0.50",
        "-2.50",
        "-0.79",
    ]


def test_returning_only_bottles_gives_a_negative_total(anna, receipt):
    receipt["items"] = [{"kind": "deposit_return", "price": "-0.08", "quantity": "20"}]
    receipt["total"] = "-1.60"
    assert anna.post("/receipts", json=receipt).status_code == 201


def test_weighed_goods_are_rounded_to_the_cent(anna, receipt):
    apples = {"name": "Äpfel", "size": "1", "unit": "kg"}
    receipt["items"] = [{"product": apples, "price": "2.50", "quantity": "0.534"}]
    receipt["total"] = "1.34"  # 1.335
    assert anna.post("/receipts", json=receipt).status_code == 201


def test_total_must_match_the_items(anna, receipt):
    receipt["total"] = "4.48"
    response = anna.post("/receipts", json=receipt)
    assert response.status_code == 422
    assert "items add up to 4.47" in response.text


@pytest.mark.parametrize("price", ["0", "-1.49", "1.499", "NaN", "Infinity"])
def test_bad_product_prices(anna, receipt, price):
    receipt["items"][0]["price"] = price
    assert anna.post("/receipts", json=receipt).status_code == 422


def test_discount_must_be_negative(anna, receipt):
    receipt["items"].append({"kind": "discount", "price": "0.50"})
    receipt["total"] = "4.97"
    assert anna.post("/receipts", json=receipt).status_code == 422


def test_date_can_be_today_but_not_tomorrow(anna, receipt):
    today = dt.datetime.now(GERMANY).date()
    receipt["date"] = str(today)
    assert anna.post("/receipts", json=receipt).status_code == 201
    receipt["date"] = str(today + dt.timedelta(days=1))
    assert anna.post("/receipts", json=receipt).status_code == 422


def test_same_shop_and_product_are_reused(anna, ben, receipt):
    first = anna.post("/receipts", json=receipt).json()
    receipt["shop"]["name"] = "REWE"
    receipt["items"][0]["product"]["name"] = "vollmilch"
    second = ben.post("/receipts", json=receipt).json()
    assert first["shop"]["id"] == second["shop"]["id"]
    assert first["items"][0]["product"]["id"] == second["items"][0]["product"]["id"]


def test_other_users_receipts_stay_hidden(anna, ben, receipt):
    url = f"/receipts/{anna.post('/receipts', json=receipt).json()['id']}"
    assert ben.get(url).status_code == 404
    assert ben.patch(url, json={"date": "2026-11-01"}).status_code == 404
    assert ben.delete(url).status_code == 404
    assert ben.get("/receipts").json() == []
    assert anna.get(url).json()["date"] == "2026-12-01"


def test_correct_a_receipt(anna, receipt):
    url = f"/receipts/{anna.post('/receipts', json=receipt).json()['id']}"
    receipt["items"][0]["price"] = "1.29"

    refused = anna.patch(url, json={"items": receipt["items"]})
    assert refused.status_code == 422
    assert anna.get(url).json()["items"][0]["price"] == "1.49"

    change = {"items": receipt["items"], "total": "3.87"}
    assert anna.patch(url, json=change).status_code == 200
    saved = anna.get(url).json()
    assert saved["total"] == "3.87"
    assert [item["price"] for item in saved["items"]] == ["1.29"]
    assert saved["shop"]["name"] == "Rewe"


def test_correcting_to_null_is_refused(anna, receipt):
    url = f"/receipts/{anna.post('/receipts', json=receipt).json()['id']}"
    assert anna.patch(url, json={"date": None}).status_code == 422


def test_delete_receipt(anna, receipt):
    url = f"/receipts/{anna.post('/receipts', json=receipt).json()['id']}"
    assert anna.delete(url).status_code == 204
    assert anna.get(url).status_code == 404
