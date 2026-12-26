from datetime import date
from decimal import Decimal, InvalidOperation

from sqlalchemy.orm import Session

from src.core.constants import SUPPORTED_CURRENCIES, TRANSACTION_TYPES
from src.database.models import Transaction
from src.database.repositories.categories import CategoryRepository
from src.database.repositories.transactions import TransactionRepository


class TransactionService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.repository = TransactionRepository(session)
        self.category_repository = CategoryRepository(session)

    @staticmethod
    def _validate_amount(value: Decimal | str | int) -> Decimal:
        try:
            amount = Decimal(str(value))
        except (InvalidOperation, ValueError):
            raise ValueError("Amount must be a valid number.") from None

        if not amount.is_finite() or amount <= 0:
            raise ValueError("Amount must be greater than zero.")

        if amount.as_tuple().exponent < -2:
            raise ValueError("Amount cannot have more than two decimal places.")

        return amount

    @staticmethod
    def _validate_exchange_rate(
        value: Decimal | str | int,
    ) -> Decimal:
        try:
            rate = Decimal(str(value))
        except (InvalidOperation, ValueError):
            raise ValueError("Exchange rate must be a valid number.") from None

        if not rate.is_finite() or rate <= 0:
            raise ValueError("Exchange rate must be greater than zero.")

        if rate.as_tuple().exponent < -8:
            raise ValueError(
                "Exchange rate cannot have more than eight decimal places."
            )

        return rate

    @staticmethod
    def _validate_currency(value: str) -> str:
        currency = value.strip().upper()

        if currency not in SUPPORTED_CURRENCIES:
            raise ValueError(f"Unsupported currency: {value}")

        return currency

    @staticmethod
    def _validate_type(value: str) -> str:
        transaction_type = value.strip().lower()

        if transaction_type not in TRANSACTION_TYPES:
            raise ValueError("Transaction type must be income or expense.")

        return transaction_type

    @staticmethod
    def _validate_date(value: date) -> date:
        if not isinstance(value, date):
            raise ValueError("Transaction date must be a valid date.")

        return value

    @staticmethod
    def _validate_description(value: str | None) -> str | None:
        if value is None:
            return None

        description = value.strip()

        if len(description) > 255:
            raise ValueError("Description cannot exceed 255 characters.")

        return description or None

    def _validate_category(
        self,
        category_id: int | None,
        transaction_type: str,
    ) -> int | None:
        if category_id is None:
            return None

        if not isinstance(category_id, int) or isinstance(category_id, bool):
            raise ValueError("Category ID must be an integer.")

        category = self.category_repository.get_by_id(category_id)

        if category is None:
            raise ValueError("Category does not exist.")

        if category.category_type != transaction_type:
            raise ValueError("Category type must match the transaction type.")

        return category_id

    def create_transaction(
        self,
        transaction_type: str,
        amount: Decimal | str | int,
        currency: str,
        reporting_currency: str,
        exchange_rate: Decimal | str | int = Decimal("1.0"),
        transaction_date: date | None = None,
        description: str | None = None,
        category_id: int | None = None,
    ) -> Transaction:
        try:
            validated_type = self._validate_type(transaction_type)

            transaction = self.repository.create(
                transaction_type=validated_type,
                amount=self._validate_amount(amount),
                currency=self._validate_currency(currency),
                reporting_currency=self._validate_currency(reporting_currency),
                exchange_rate=self._validate_exchange_rate(exchange_rate),
                transaction_date=self._validate_date(transaction_date or date.today()),
                description=self._validate_description(description),
                category_id=self._validate_category(
                    category_id,
                    validated_type,
                ),
            )

            self.session.commit()
            return transaction

        except Exception:
            self.session.rollback()
            raise

    def get_transaction(self, transaction_id: int) -> Transaction | None:
        return self.repository.get_by_id(transaction_id)

    def list_transactions(
        self,
        transaction_type: str | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        reporting_currency: str | None = None,
    ) -> list[Transaction]:
        if transaction_type is not None:
            transaction_type = self._validate_type(transaction_type)

        if start_date is not None:
            self._validate_date(start_date)

        if end_date is not None:
            self._validate_date(end_date)

        if start_date and end_date and start_date > end_date:
            raise ValueError("Start date cannot be after end date.")

        return self.repository.list_all(
            transaction_type=transaction_type,
            start_date=start_date,
            end_date=end_date,
            reporting_currency=reporting_currency,
        )

    def update_transaction(
        self,
        transaction_id: int,
        **updates: object,
    ) -> Transaction | None:
        try:
            current = self.repository.get_by_id(transaction_id)

            if current is None:
                return None

            validators = {
                "transaction_type": self._validate_type,
                "amount": self._validate_amount,
                "currency": self._validate_currency,
                "reporting_currency": self._validate_currency,
                "exchange_rate": self._validate_exchange_rate,
                "transaction_date": self._validate_date,
                "description": self._validate_description,
            }

            allowed_fields = set(validators) | {"category_id"}
            invalid_fields = set(updates) - allowed_fields

            if invalid_fields:
                raise ValueError(
                    f"Unsupported transaction fields: "
                    f"{', '.join(sorted(invalid_fields))}"
                )

            validated_updates = {
                field: validators[field](value)
                for field, value in updates.items()
                if field in validators
            }

            resulting_type = validated_updates.get(
                "transaction_type",
                current.transaction_type,
            )

            resulting_category_id = updates.get(
                "category_id",
                current.category_id,
            )

            validated_category_id = self._validate_category(
                resulting_category_id,
                resulting_type,
            )
            validated_updates["category_id"] = validated_category_id

            transaction = self.repository.update(
                transaction_id,
                **validated_updates,
            )
            self.session.flush()
            self.session.commit()
            return transaction

        except Exception:
            self.session.rollback()
            raise

    def delete_transaction(self, transaction_id: int) -> bool:
        try:
            deleted = self.repository.delete(transaction_id)
            self.session.commit()
            return deleted

        except Exception:
            self.session.rollback()
            raise
