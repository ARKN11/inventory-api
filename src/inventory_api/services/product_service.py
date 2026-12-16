from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from inventory_api.models import Product
from inventory_api.repositories.category_repository import CategoryRepository
from inventory_api.repositories.product_repository import ProductRepository
from inventory_api.schemas.product import (
    ProductCreateData,
    ProductData,
    ProductUpdateData,
)


class ProductService:
    def __init__(self, session: AsyncSession) -> None:
        self.product_repository = ProductRepository(session)
        self.category_repository = CategoryRepository(session)
        self.session = session

    @staticmethod
    def _to_data(product: Product) -> ProductData:
        return {
            "id": product.id,
            "name": product.name,
            "price": float(product.price),
            "stock": product.stock,
            "category": product.category.name,
        }

    async def get_products(
        self,
        category: str | None,
        search: str | None,
        skip: int,
        limit: int,
    ) -> list[ProductData]:
        products = await self.product_repository.get_all(
            category=category,
            search=search,
            skip=skip,
            limit=limit,
        )
        return [self._to_data(product) for product in products]

    async def get_product(self, product_id: int) -> ProductData | None:
        product = await self.product_repository.get_by_id(product_id)

        if product is None:
            return None

        return self._to_data(product)

    async def create_product(
        self,
        product_data: ProductCreateData,
    ) -> ProductData:
        async with self.session.begin():
            category = await self.category_repository.get_by_name(
                product_data["category"]
            )

            if category is None:
                raise ValueError("Category not found.")

            product = await self.product_repository.create(
                name=product_data["name"],
                price=Decimal(str(product_data["price"])),
                stock=product_data["stock"],
                category=category,
            )

            result = self._to_data(product)

        return result

    async def update_product(
        self,
        product_id: int,
        product_data: ProductUpdateData,
    ) -> ProductData | None:
        async with self.session.begin():
            product = await self.product_repository.get_by_id(product_id)

            if product is None:
                return None

            if "name" in product_data:
                product.name = product_data["name"]

            if "price" in product_data:
                product.price = Decimal(str(product_data["price"]))

            if "stock" in product_data:
                product.stock = product_data["stock"]

            if "category" in product_data:
                category = await self.category_repository.get_by_name(
                    product_data["category"]
                )

                if category is None:
                    raise ValueError("Category not found.")

                product.category = category

            updated_product = await self.product_repository.update(product)
            result = self._to_data(updated_product)

        return result

    async def delete_product(self, product_id: int) -> bool:
        async with self.session.begin():
            product = await self.product_repository.get_by_id(product_id)

            if product is None:
                return False

            await self.product_repository.delete(product)

        return True

    async def increase_stock(
        self,
        product_id: int,
        amount: int,
    ) -> ProductData | None:
        if amount <= 0:
            raise ValueError("Amount must be a positive integer.")

        async with self.session.begin():
            product = await self.product_repository.get_by_id(product_id)

            if product is None:
                return None

            product.stock += amount
            updated_product = await self.product_repository.update(product)
            result = self._to_data(updated_product)

        return result
