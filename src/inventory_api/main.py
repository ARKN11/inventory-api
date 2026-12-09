import logging

from fastapi import FastAPI

from inventory_api.routers.products import router as products_router
from inventory_api.middleware.observability import (
    observability_middleware,
)

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="Inventory API",
    description="An inventory management REST API.",
    version="0.1.0",
)

app.middleware("http")(observability_middleware)


@app.get("/", tags=["Root"])
def root() -> dict[str, str]:
    return {"message": "Inventory API"}


app.include_router(products_router)
