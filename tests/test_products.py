import pytest


@pytest.fixture(autouse=True)
def milk(anna, receipt):
    return anna.post("/receipts", json=receipt).json()


@pytest.mark.parametrize("search", ["milch", "MILCH", "weihen voll"])
def test_search_finds_name_and_brand(client, search):
    found = client.get("/products", params={"search": search}).json()
    assert [product["name"] for product in found] == ["Vollmilch"]


@pytest.mark.parametrize("search", ["butter", "%", "voll butter"])
def test_search_without_a_match(client, search):
    assert client.get("/products", params={"search": search}).json() == []


@pytest.mark.parametrize("search", ["", "  ", "\x00"])
def test_empty_search_is_refused(client, search):
    response = client.get("/products", params={"search": search})
    assert response.status_code == 422


def test_products_without_a_receipt_are_left_out(anna, milk):
    anna.delete(f"/receipts/{milk['id']}")
    assert anna.get("/products", params={"search": "milch"}).json() == []
