from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from inventory_api.schemas.permission import PermissionResponse


class RoleCreate(BaseModel):
    name: str = Field(
        min_length=2,
        max_length=50,
        pattern=r"^[a-z][a-z0-9_]*$",
    )
    description: str | None = Field(default=None, max_length=255)


class RoleUpdate(BaseModel):
    name: str | None = Field(
        default=None,
        min_length=2,
        max_length=50,
        pattern=r"^[a-z][a-z0-9_]*$",
    )
    description: str | None = Field(default=None, max_length=255)

    @model_validator(mode="after")
    def require_update_field(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")
        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("name cannot be null.")
        return self


class RoleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    permissions: list[PermissionResponse] = Field(default_factory=list)


class RolePermissionUpdate(BaseModel):
    permission_ids: list[int] = Field(max_length=100)

    @model_validator(mode="after")
    def require_unique_positive_ids(self) -> Self:
        if any(permission_id <= 0 for permission_id in self.permission_ids):
            raise ValueError("Permission IDs must be positive integers.")
        if len(set(self.permission_ids)) != len(self.permission_ids):
            raise ValueError("Permission IDs must be unique.")
        return self
