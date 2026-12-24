from typing import Annotated, cast

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from inventory_api.database.connection import get_session
from inventory_api.dependencies.permissions import require_permission
from inventory_api.schemas.category import (
    CategoryCreate,
    CategoryCreateData,
    CategoryData,
    CategoryResponse,
    CategoryUpdate,
)
from inventory_api.services.category_service import CategoryService

router = APIRouter(prefix="/categories", tags=["Categories"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]


@router.get(
    "",
    response_model=list[CategoryResponse],
    dependencies=[Depends(require_permission("categories:read"))],
)
async def get_categories(session: SessionDep) -> list[CategoryData]:
    service = CategoryService(session)
    return await service.get_categories()


@router.get(
    "/{category_id}",
    response_model=CategoryResponse,
    dependencies=[Depends(require_permission("categories:read"))],
)
async def get_category(
    category_id: int,
    session: SessionDep,
) -> CategoryData:
    service = CategoryService(session)
    category = await service.get_category(category_id)

    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found.",
        )

    return category


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=CategoryResponse,
    dependencies=[Depends(require_permission("categories:create"))],
)
async def create_category(
    category: CategoryCreate,
    session: SessionDep,
) -> CategoryData:
    service = CategoryService(session)

    try:
        return await service.create_category(
            cast(CategoryCreateData, category.model_dump())
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error


@router.put(
    "/{category_id}",
    response_model=CategoryResponse,
    dependencies=[Depends(require_permission("categories:update"))],
)
async def update_category(
    category_id: int,
    category: CategoryUpdate,
    session: SessionDep,
) -> CategoryData:
    service = CategoryService(session)

    try:
        updated_category = await service.update_category(
            category_id,
            category.name,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    if updated_category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found.",
        )

    return updated_category


@router.delete(
    "/{category_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_permission("categories:delete"))],
)
async def delete_category(
    category_id: int,
    session: SessionDep,
) -> None:
    service = CategoryService(session)

    try:
        deleted = await service.delete_category(category_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found.",
        )
