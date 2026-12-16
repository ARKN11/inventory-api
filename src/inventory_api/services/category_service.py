from sqlalchemy.ext.asyncio import AsyncSession

from inventory_api.models import Category
from inventory_api.repositories.category_repository import CategoryRepository
from inventory_api.schemas.category import CategoryCreateData, CategoryData


class CategoryService:
    def __init__(self, session: AsyncSession) -> None:
        self.repository = CategoryRepository(session)
        self.session = session

    @staticmethod
    def _to_data(category: Category) -> CategoryData:
        return {
            "id": category.id,
            "name": category.name,
        }

    async def get_categories(self) -> list[CategoryData]:
        categories = await self.repository.get_all()
        return [self._to_data(category) for category in categories]

    async def get_category(self, category_id: int) -> CategoryData | None:
        category = await self.repository.get_by_id(category_id)

        if category is None:
            return None

        return self._to_data(category)

    async def create_category(
        self,
        category_data: CategoryCreateData,
    ) -> CategoryData:
        async with self.session.begin():
            existing = await self.repository.get_by_name(category_data["name"])

            if existing is not None:
                raise ValueError("Category already exists.")

            category = await self.repository.create(category_data["name"])
            result = self._to_data(category)

        return result

    async def update_category(
        self,
        category_id: int,
        name: str,
    ) -> CategoryData | None:
        async with self.session.begin():
            category = await self.repository.get_by_id(category_id)

            if category is None:
                return None

            existing = await self.repository.get_by_name(name)

            if existing is not None and existing.id != category_id:
                raise ValueError("Category already exists.")

            category.name = name
            updated_category = await self.repository.update(category)
            result = self._to_data(updated_category)

        return result

    async def delete_category(self, category_id: int) -> bool:
        async with self.session.begin():
            category = await self.repository.get_by_id(category_id)

            if category is None:
                return False

            if await self.repository.has_products(category_id):
                raise ValueError("Cannot delete a category that contains products.")

            await self.repository.delete(category)

        return True
