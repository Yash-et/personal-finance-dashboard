from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database.models import Category


class CategoryRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(
        self,
        name: str,
        category_type: str,
        is_default: bool = False,
    ) -> Category:
        category = Category(
            name=name,
            category_type=category_type,
            is_default=is_default,
        )

        self.session.add(category)
        self.session.flush()

        return category

    def get_by_id(self, category_id: int) -> Category | None:
        return self.session.get(Category, category_id)

    def list_all(
        self,
        category_type: str | None = None,
    ) -> list[Category]:
        statement = select(Category)

        if category_type:
            statement = statement.where(Category.category_type == category_type)

        statement = statement.order_by(
            Category.category_type,
            Category.name,
        )

        return list(self.session.scalars(statement).all())

    def update(
        self,
        category_id: int,
        **updates: object,
    ) -> Category | None:
        category = self.get_by_id(category_id)

        if category is None:
            return None

        allowed_fields = {"name", "category_type"}
        invalid_fields = set(updates) - allowed_fields

        if invalid_fields:
            raise ValueError(
                f"Unsupported category fields: {', '.join(sorted(invalid_fields))}"
            )

        for field, value in updates.items():
            setattr(category, field, value)

        self.session.flush()

        return category

    def delete(self, category_id: int) -> bool:
        category = self.get_by_id(category_id)

        if category is None:
            return False

        self.session.delete(category)
        self.session.flush()

        return True
