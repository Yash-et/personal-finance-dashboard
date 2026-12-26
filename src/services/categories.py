from sqlalchemy.orm import Session

from src.core.constants import TRANSACTION_TYPES
from src.database.models import Category
from src.database.repositories.categories import CategoryRepository

DEFAULT_CATEGORIES = {
    "income": [
        "Salary",
        "Freelance",
        "Business",
        "Investment",
        "Other Income",
    ],
    "expense": [
        "Food",
        "Rent",
        "Transport",
        "Utilities",
        "Healthcare",
        "Shopping",
        "Entertainment",
        "Education",
        "Travel",
        "Other Expense",
    ],
}


class CategoryService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.repository = CategoryRepository(session)

    @staticmethod
    def _validate_type(category_type: str) -> str:
        value = category_type.strip().lower()

        if value not in TRANSACTION_TYPES:
            raise ValueError("Category type must be income or expense.")

        return value

    @staticmethod
    def _validate_name(name: str) -> str:
        if not isinstance(name, str):
            raise ValueError("Category name must be text.")

        value = name.strip()

        if not value:
            raise ValueError("Category name cannot be empty.")

        if len(value) > 50:
            raise ValueError("Category name cannot exceed 50 characters.")

        return value

    def seed_default_categories(self) -> int:
        """Create missing built-in categories without duplicating existing ones."""
        created_count = 0

        try:
            for category_type, names in DEFAULT_CATEGORIES.items():
                existing = {
                    category.name.casefold()
                    for category in self.repository.list_all(category_type)
                }

                for name in names:
                    if name.casefold() not in existing:
                        self.repository.create(
                            name=name,
                            category_type=category_type,
                            is_default=True,
                        )
                        created_count += 1

            self.session.commit()
            return created_count

        except Exception:
            self.session.rollback()
            raise

    def create_category(
        self,
        name: str,
        category_type: str,
    ) -> Category:
        try:
            validated_name = self._validate_name(name)
            validated_type = self._validate_type(category_type)

            existing = self.repository.list_all(validated_type)

            if any(
                item.name.casefold() == validated_name.casefold() for item in existing
            ):
                raise ValueError(
                    "A category with this name already exists "
                    "for this transaction type."
                )

            category = self.repository.create(
                name=validated_name,
                category_type=validated_type,
            )

            self.session.commit()
            return category

        except Exception:
            self.session.rollback()
            raise

    def get_category(self, category_id: int) -> Category | None:
        return self.repository.get_by_id(category_id)

    def list_categories(
        self,
        category_type: str | None = None,
    ) -> list[Category]:
        if category_type is not None:
            category_type = self._validate_type(category_type)

        return self.repository.list_all(category_type)

    def update_category(
        self,
        category_id: int,
        name: str,
    ) -> Category | None:
        try:
            category = self.repository.get_by_id(category_id)

            if category is None:
                return None

            if category.is_default:
                raise ValueError("Built-in categories cannot be edited.")

            validated_name = self._validate_name(name)

            existing = self.repository.list_all(category.category_type)

            if any(
                item.id != category_id
                and item.name.casefold() == validated_name.casefold()
                for item in existing
            ):
                raise ValueError(
                    "A category with this name already exists "
                    "for this transaction type."
                )

            updated = self.repository.update(
                category_id,
                name=validated_name,
            )

            self.session.commit()
            return updated

        except Exception:
            self.session.rollback()
            raise

    def delete_category(self, category_id: int) -> bool:
        try:
            category = self.repository.get_by_id(category_id)

            if category is None:
                return False

            if category.is_default:
                raise ValueError("Built-in categories cannot be deleted.")

            if category.transactions:
                raise ValueError(
                    "Categories assigned to transactions cannot be deleted."
                )

            deleted = self.repository.delete(category_id)
            self.session.commit()
            return deleted

        except Exception:
            self.session.rollback()
            raise
