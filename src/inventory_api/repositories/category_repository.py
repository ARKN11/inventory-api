from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from inventory_api.models import Category, Product


class CategoryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_all(self) -> list[Category]:
        statement = select(Category).order_by(Category.id)
        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def get_by_id(self, category_id: int) -> Category | None:
        statement = select(Category).where(Category.id == category_id)
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def get_by_name(self, name: str) -> Category | None:
        statement = select(Category).where(Category.name.ilike(name))
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def has_products(self, category_id: int) -> bool:
        statement = (
            select(Product.id).where(Product.category_id == category_id).limit(1)
        )
        result = await self.session.execute(statement)
        return result.scalar_one_or_none() is not None

    async def create(self, name: str) -> Category:
        category = Category(name=name)
        self.session.add(category)
        await self.session.flush()
        await self.session.refresh(category)
        return category

    async def update(self, category: Category) -> Category:
        await self.session.flush()
        await self.session.refresh(category)
        return category

    async def delete(self, category: Category) -> None:
        await self.session.delete(category)
        await self.session.flush()
