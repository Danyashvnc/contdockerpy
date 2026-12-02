from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from database import DbSession, insert_unique
from dependencies import AdminUser, CurrentUser, get_current_user
from models import Order, Product, User
from schemas import OrderCreate, OrderPublic, ProductCreate, ProductPublic, UserPublic

router = APIRouter(tags=["Каталог и заказы"])
ProductID = Annotated[int, Path(gt=0, le=2147483647)]


@router.get("/products", response_model=list[ProductPublic])
def list_products(
    session: DbSession,
    max_price: Annotated[Decimal | None, Query(ge=0, max_digits=12, decimal_places=2)] = None,
):
    query = select(Product).order_by(Product.id)
    if max_price is not None:
        query = query.where(Product.price <= max_price)
    return session.scalars(query).all()


@router.get("/products/{product_id}", response_model=ProductPublic)
def get_product(product_id: ProductID, session: DbSession):
    product = session.get(Product, product_id)
    if product is None:
        raise HTTPException(404, "Товар не найден")
    return product


@router.post("/products", response_model=ProductPublic, status_code=201, dependencies=[Depends(get_current_user)])
def create_product(data: ProductCreate, session: DbSession):
    product = Product(**data.model_dump())
    insert_unique(session, product, "Товар с таким названием уже существует")
    return product


@router.get("/orders", response_model=list[OrderPublic])
def list_orders(session: DbSession, current_user: CurrentUser):
    query = (
        select(Order).where(Order.user_id == current_user.id)
        .options(selectinload(Order.products)).order_by(Order.id)
    )
    return session.scalars(query).all()


@router.post("/orders", response_model=OrderPublic, status_code=201)
def create_order(data: OrderCreate, session: DbSession, current_user: CurrentUser):
    product_ids = set(data.product_ids)
    if len(product_ids) != len(data.product_ids):
        raise HTTPException(422, "Товары в заказе должны различаться")
    products = session.scalars(select(Product).where(Product.id.in_(product_ids)).order_by(Product.id)).all()
    if len(products) != len(product_ids):
        raise HTTPException(404, "Один или несколько товаров не найдены")
    order = Order(user_id=current_user.id, total_price=sum(p.price for p in products), products=products)
    session.add(order)
    session.commit()
    return order


@router.get("/users", response_model=list[UserPublic])
def list_users(session: DbSession, admin: AdminUser):
    return session.scalars(select(User).order_by(User.id)).all()
