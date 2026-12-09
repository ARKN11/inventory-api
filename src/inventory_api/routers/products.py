from typing import Annotated, cast

from fastapi import APIRouter, Query, status, Depends

from inventory_api.exceptions.http import (
    invalid_product_data,
    product_not_found,
)
from inventory_api.schemas.product import (
    ProductCreate,
    ProductCreateData,
    ProductData,
    ProductReplacement,
    ProductResponse,
    ProductUpdate,
    ProductUpdateData,
)
from inventory_api.services import product_service
from inventory_api.dependencies.pagination import get_pagination

router = APIRouter(prefix="/products", tags=["Products"])


@router.get("", response_model=list[ProductResponse])
def get_products(
    pagination: Annotated[dict[str, int], Depends(get_pagination)],
    category: str | None = Query(default=None, min_length=2, max_length=100),
    search: str | None = Query(default=None, min_length=2, max_length=100),
) -> list[ProductData]:
    try:
        products = product_service.get_products(
            category, search, pagination["skip"], pagination["limit"]
        )
    except ValueError as e:
        raise invalid_product_data(message=str(e)) from e
    return products


@router.get("/{product_id}", response_model=ProductResponse)
def get_product(product_id: int) -> ProductData:
    product = product_service.get_product(product_id)
    if product is None:
        raise product_not_found()
    return product


@router.post("", status_code=status.HTTP_201_CREATED, response_model=ProductResponse)
def create_product(product: ProductCreate) -> ProductData:
    new_product = product_service.create_product(
        cast(ProductCreateData, product.model_dump())
    )
    return new_product


@router.put("/{product_id}", response_model=ProductResponse)
def update_product(product_id: int, product: ProductReplacement) -> ProductData:
    new_product = product_service.update_product(
        product_id, cast(ProductUpdateData, product.model_dump())
    )
    if new_product is None:
        raise product_not_found()
    return new_product


@router.patch("/{product_id}", response_model=ProductResponse)
def partial_update_product(product_id: int, product: ProductUpdate) -> ProductData:
    for field in product.model_fields_set:
        if getattr(product, field) is None:
            raise invalid_product_data(message=f"Field '{field}' cannot be set to None")
    updated_product = product_service.update_product(
        product_id, cast(ProductUpdateData, product.model_dump(exclude_unset=True))
    )
    if updated_product is None:
        raise product_not_found()
    return updated_product


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id: int) -> None:
    deleted = product_service.delete_product(product_id)
    if not deleted:
        raise product_not_found()


@router.post("/{product_id}/increase-stock", response_model=ProductResponse)
def increase_stock(product_id: int, quantity: int = Query(gt=0)) -> ProductData:
    try:
        updated_product = product_service.increase_stock(product_id, quantity)
    except ValueError as e:
        raise invalid_product_data(message=str(e)) from e
    if updated_product is None:
        raise product_not_found()
    return updated_product
