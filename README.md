# Grocery Price Tracker

Save your grocery receipts, see how prices change and find the cheapest shop near you. Made for students and families in Germany.

- Search a product and see which shop near your postcode or city sells it cheapest
- Compare packs of different sizes by their price per kg, litre or piece
- See how the price changed over time
- Type in your receipts, correct them or delete them
- Use it in German or English

Not finished yet: reading receipts from a photo, matching products that shops name differently, comparing a whole shopping list, and price alerts.

Built with Python, FastAPI, SQLAlchemy, Alembic and PostgreSQL. The web pages are plain HTML, CSS and JavaScript.

## Run it with Docker

```bash
docker compose up --build
```

Then open http://localhost:8000.

## Run it without Docker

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

Open http://localhost:8000. The API is described at http://localhost:8000/api/docs.

## Tests

```bash
pytest
```

The tests empty the database in `TEST_DATABASE_URL`, so don't point it at real data.

## Folders

```
app/            the server: tables, checks, API and price rules
app/data/       German postcodes
migrations/     changes to the database tables
web/            the web pages
web/style.css   colours, font and spacing for all pages
web/js/text.js  all words on the site, in English and German
tests/
```

## Put it online

The free plans of three services are enough to start:

1. **Neon** for the database. Create a project in Frankfurt and copy the connection string.
2. **Render** for the server. Create a Blueprint from this repository and paste the connection string as `DATABASE_URL`.
3. **Netlify** for the web pages. First put your Render address into `netlify.toml`, then import this repository.

Render's free server sleeps after 15 quiet minutes, so the first visit after a break takes about a minute.

Before opening it to everyone, fill in the marked gaps in `web/privacy.html`.

## How receipts work

- The items have to add up to the receipt total.
- Discounts, returned bottles and returned items are separate lines with a negative price.
- Products and shops are shared between users. Receipts are only visible to the person who added them.

## How prices are compared

- Prices are compared per kg, litre or piece, across all sizes of a product. 1 kg for 3.50 beats 500 g for 2.00.
- Each shop counts with its newest price from the last 90 days. Coupons are left out.
- Distances are straight lines between the middle of two postcode areas, so they are approximate. In a few cities, such as Stuttgart, many postcodes share one position in the data.

Postcode data: [GeoNames](https://www.geonames.org/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), via [zauberware](https://github.com/zauberware/postal-codes-json-xml-csv). Reduced to the columns used here. Font: [Figtree](https://github.com/erikdkennedy/figtree), SIL Open Font License.
