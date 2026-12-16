from typing import Annotated, TypedDict

from pydantic import BaseModel, Field, field_validator

CategoryName = Annotated[str, Field(min_length=2, max_length=100)]


def validate_category_name(value: str) -> str:
    if not value.strip():
        raise ValueError("Category name cannot contain only whitespace")

    return value.strip()


class CategoryCreate(BaseModel):
    name: CategoryName

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return validate_category_name(value)


class CategoryUpdate(BaseModel):
    name: CategoryName

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return validate_category_name(value)


class CategoryResponse(BaseModel):
    id: int
    name: str


class CategoryData(TypedDict):
    id: int
    name: str


class CategoryCreateData(TypedDict):
    name: str
