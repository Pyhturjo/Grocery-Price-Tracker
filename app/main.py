from fastapi import FastAPI

from app.routes import auth, products, receipts

app = FastAPI(title="Grocery Price Tracker")
app.include_router(auth.router)
app.include_router(receipts.router)
app.include_router(products.router)
