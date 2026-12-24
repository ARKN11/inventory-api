import logging

from fastapi.middleware.cors import CORSMiddleware
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from inventory_api.database.connection import engine
from inventory_api.middleware.observability import observability_middleware
from inventory_api.routers.access_control import router as access_control_router
from inventory_api.routers.auth import router as auth_router
from inventory_api.routers.categories import router as categories_router
from inventory_api.routers.products import router as products_router

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    yield
    await engine.dispose()


app = FastAPI(
    title="Inventory API",
    lifespan=lifespan,
    description="An inventory management REST API.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.middleware("http")(observability_middleware)


@app.get("/", tags=["Root"])
def root() -> dict[str, str]:
    return {"message": "Inventory API"}


app.include_router(products_router, prefix="/api/v1")
app.include_router(categories_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(access_control_router, prefix="/api/v1")
