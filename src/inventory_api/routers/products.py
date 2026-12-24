from typing import Annotated, cast

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from inventory_api.database.connection import get_session
from inventory_api.dependencies.permissions import require_permission
from inventory_api.exceptions.http import (
    invalid_product_data,
    product_not_found,
)
from inventory_api.schemas.product import (
    ProductCreate,
    ProductCreateData,
    ProductData,
    ProductFilters,
    ProductReplacement,
    ProductResponse,
    ProductUpdate,
    ProductUpdateData,
)
from inventory_api.services.product_service import ProductService

router = APIRouter(prefix="/products", tags=["Products"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]


@router.get(
    "",
    response_model=list[ProductResponse],
    dependencies=[Depends(require_permission("products:read"))],
)
async def get_products(
    session: SessionDep,
    filters: Annotated[ProductFilters, Query()],
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
) -> list[ProductData]:
    service = ProductService(session)
    return await service.get_products(
        filters.category,
        filters.search,
        skip,
        limit,
    )


@router.get(
    "/{product_id}",
    response_model=ProductResponse,
    dependencies=[Depends(require_permission("products:read"))],
)
async def get_product(
    product_id: int,
    session: SessionDep,
) -> ProductData:
    service = ProductService(session)
    product = await service.get_product(product_id)

    if product is None:
        raise product_not_found()

    return product


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=ProductResponse,
    dependencies=[Depends(require_permission("products:create"))],
)
async def create_product(
    product: ProductCreate,
    session: SessionDep,
) -> ProductData:
    service = ProductService(session)

    try:
        return await service.create_product(
            cast(ProductCreateData, product.model_dump())
        )
    except ValueError as error:
        raise invalid_product_data(str(error)) from error


@router.put(
    "/{product_id}",
    response_model=ProductResponse,
    dependencies=[Depends(require_permission("products:update"))],
)
async def update_product(
    product_id: int,
    product: ProductReplacement,
    session: SessionDep,
) -> ProductData:
    service = ProductService(session)

    try:
        updated_product = await service.update_product(
            product_id,
            cast(ProductUpdateData, product.model_dump()),
        )
    except ValueError as error:
        raise invalid_product_data(str(error)) from error

    if updated_product is None:
        raise product_not_found()

    return updated_product


@router.patch(
    "/{product_id}",
    response_model=ProductResponse,
    dependencies=[Depends(require_permission("products:update"))],
)
async def partial_update_product(
    product_id: int,
    product: ProductUpdate,
    session: SessionDep,
) -> ProductData:
    service = ProductService(session)

    try:
        updated_product = await service.update_product(
            product_id,
            cast(ProductUpdateData, product.model_dump(exclude_unset=True)),
        )
    except ValueError as error:
        raise invalid_product_data(str(error)) from error

    if updated_product is None:
        raise product_not_found()

    return updated_product


@router.delete(
    "/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_permission("products:delete"))],
)
async def delete_product(
    product_id: int,
    session: SessionDep,
) -> None:
    service = ProductService(session)

    deleted = await service.delete_product(product_id)

    if not deleted:
        raise product_not_found()


@router.post(
    "/{product_id}/increase-stock",
    response_model=ProductResponse,
    dependencies=[Depends(require_permission("inventory:update"))],
)
async def increase_stock(
    product_id: int,
    session: SessionDep,
    quantity: int = Query(gt=0),
) -> ProductData:
    service = ProductService(session)

    try:
        updated_product = await service.increase_stock(product_id, quantity)
    except ValueError as error:
        raise invalid_product_data(str(error)) from error

    if updated_product is None:
        raise product_not_found()

    return updated_product
