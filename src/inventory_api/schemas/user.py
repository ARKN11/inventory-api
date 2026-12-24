from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr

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
