from datetime import date
from decimal import Decimal, InvalidOperation

from sqlalchemy.orm import Session

from src.core.constants import SUPPORTED_CURRENCIES, TRANSACTION_TYPES
from src.database.models import Transaction
from src.database.repositories.transactions import TransactionRepository


class TransactionService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.repository = TransactionRepository(session)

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

    def create_transaction(
        self,
        transaction_type: str,
        amount: Decimal | str | int,
        currency: str,
        reporting_currency: str,
        exchange_rate: Decimal | str | int = Decimal("1.0"),
        transaction_date: date | None = None,
        description: str | None = None,
    ) -> Transaction:
        try:
            transaction = self.repository.create(
                transaction_type=self._validate_type(transaction_type),
                amount=self._validate_amount(amount),
                currency=self._validate_currency(currency),
                reporting_currency=self._validate_currency(reporting_currency),
                exchange_rate=self._validate_exchange_rate(exchange_rate),
                transaction_date=self._validate_date(transaction_date or date.today()),
                description=self._validate_description(description),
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

            invalid_fields = set(updates) - set(validators)

            if invalid_fields:
                raise ValueError(
                    f"Unsupported transaction fields: "
                    f"{', '.join(sorted(invalid_fields))}"
                )

            validated_updates = {
                field: validators[field](value) for field, value in updates.items()
            }

            transaction = self.repository.update(
                transaction_id,
                **validated_updates,
            )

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
