from pathlib import Path

from fastapi import APIRouter, FastAPI
from fastapi.staticfiles import StaticFiles

from app.routes import auth, products, receipts

WEB = Path(__file__).parents[1] / "web"

app = FastAPI(
    title="Grocery Price Tracker",
    docs_url="/api/docs",
    redoc_url=None,
    openapi_url="/api/openapi.json",
)
api = APIRouter(prefix="/api")


@api.get("/health", include_in_schema=False)
def health():
    return {"status": "ok"}


api.include_router(auth.router)
api.include_router(receipts.router)
api.include_router(products.router)
app.include_router(api)

# Netlify serves these files on the live site. This is for running it locally.
app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
