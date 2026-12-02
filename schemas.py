from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator

from models import UserRole

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
RecordID = Annotated[int, Field(gt=0, le=2147483647)]


class UserRegister(BaseModel):
    name: Name | None = None
    email: EmailStr
    password: str = Field(min_length=6)

    @field_validator("password")
    @classmethod
    def validate_password_length(cls, password: str) -> str:
        if len(password.encode("utf-8")) > 72:
            raise ValueError("Пароль должен занимать не больше 72 байт")
        return password


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str | None
    email: str
    role: UserRole


class RoleUpdate(BaseModel):
    role: UserRole


class ProductCreate(BaseModel):
    name: Name
    price: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


class ProductPublic(ProductCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


class OrderCreate(BaseModel):
    product_ids: list[RecordID] = Field(min_length=1, max_length=100)


class OrderPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    total_price: Decimal
    products: list[ProductPublic]
