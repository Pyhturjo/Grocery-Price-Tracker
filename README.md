# Grocery Price Tracker

Save your grocery receipts, see how prices change and find the cheapest shop near you. Made for students and families in Germany.

Work in progress. The API can save receipts, search products, show price history and find the cheapest shop near a postcode or city. The web pages come next.

## Run it locally

You need Python 3.13 and PostgreSQL.

Create the databases:

```sql
CREATE ROLE grocery LOGIN PASSWORD 'grocery';
CREATE DATABASE grocery OWNER grocery;
CREATE DATABASE grocery_test OWNER grocery;
```

Install the packages. On Windows, activate with `.venv\Scripts\activate` instead.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

Copy `.env.example` to `.env` and fill in `SECRET_KEY`. Then create the tables and start the app:

```bash
alembic upgrade head
uvicorn app.main:app --reload
```

Open http://localhost:8000/docs to try the API.

## Tests

```bash
pytest
```

The tests empty the database in `TEST_DATABASE_URL`, so don't point it at real data.

## How receipts work

- The items have to add up to the receipt total.
- Discounts, returned bottles and returned items are separate lines with a negative price.
- Products and shops are shared between users. Receipts are only visible to the person who added them.

## How prices are compared

- Prices are compared per kg, litre or piece, across all sizes of a product. 1 kg for 3.50 beats 500 g for 2.00.
- Each shop counts with its newest price from the last 90 days. Coupons are left out.
- Distances are straight lines between the middle of two postcode areas, so they are approximate. In a few cities, such as Stuttgart, many postcodes share one position in the data.

Postcode data: [GeoNames](https://www.geonames.org/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), via [zauberware](https://github.com/zauberware/postal-codes-json-xml-csv). Reduced to the columns used here.
