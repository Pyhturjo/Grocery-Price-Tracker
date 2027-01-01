# Grocery Price Tracker

Save your grocery receipts, see how prices change and find the cheapest shop near you. Made for students and families in Germany.

Work in progress. Right now you can sign up, type in a receipt, correct or delete it, and search products. Price history and the cheapest shop nearby come next.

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
