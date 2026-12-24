from typing import Annotated, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    SecretStr,
    model_validator,
)

UserEmail = Annotated[EmailStr, Field(max_length=255)]
UserPassword = Annotated[SecretStr, Field(min_length=8, max_length=128)]


class UserBase(BaseModel):
    email: UserEmail


class UserCreate(UserBase):
    password: UserPassword
    role_id: int = Field(gt=0)


class UserResponse(UserBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    is_active: bool
    role_id: int


class UserLogin(UserBase):
    password: UserPassword


class UserUpdate(BaseModel):
    is_active: bool | None = None
    role_id: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def require_update_field(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")
        if "is_active" in self.model_fields_set and self.is_active is None:
            raise ValueError("is_active cannot be null.")
        if "role_id" in self.model_fields_set and self.role_id is None:
            raise ValueError("role_id cannot be null.")
        return self
