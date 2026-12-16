from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from inventory_api.models import Category, Product


class ProductRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, product_id: int) -> Product | None:
        statement = (
            select(Product)
            .options(selectinload(Product.category))
            .where(Product.id == product_id)
        )
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def get_all(
        self,
        *,
        skip: int = 0,
        limit: int = 10,
        category: str | None = None,
        search: str | None = None,
    ) -> list[Product]:
        statement = select(Product).options(selectinload(Product.category))

        if category is not None:
            statement = statement.join(Product.category).where(
                Category.name.ilike(category)
            )

        if search is not None:
            statement = statement.where(Product.name.ilike(f"%{search}%"))

        statement = statement.offset(skip).limit(limit)

        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def create(
        self,
        *,
        name: str,
        price: Decimal,
        stock: int,
        category: Category,
    ) -> Product:
        product = Product(
            name=name,
            price=price,
            stock=stock,
            category=category,
        )

        self.session.add(product)
        await self.session.flush()
        await self.session.refresh(product)

        return product

    async def update(self, product: Product) -> Product:
        await self.session.flush()
        await self.session.refresh(product)
        return product

    async def delete(self, product: Product) -> None:
        await self.session.delete(product)
        await self.session.flush()
