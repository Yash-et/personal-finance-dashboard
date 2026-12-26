from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database.models import Transaction


class TransactionRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(
        self,
        transaction_type: str,
        amount: Decimal,
        currency: str,
        reporting_currency: str,
        exchange_rate: Decimal = Decimal("1.0"),
        transaction_date: date | None = None,
        description: str | None = None,
        category_id: int | None = None,
    ) -> Transaction:
        transaction = Transaction(
            transaction_type=transaction_type,
            amount=amount,
            currency=currency,
            reporting_currency=reporting_currency,
            exchange_rate=exchange_rate,
            transaction_date=transaction_date or date.today(),
            description=description,
            category_id=category_id,
        )

        self.session.add(transaction)
        self.session.flush()

        return transaction

    def get_by_id(self, transaction_id: int) -> Transaction | None:
        return self.session.get(Transaction, transaction_id)

    def list_all(
        self,
        transaction_type: str | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        reporting_currency: str | None = None,
    ) -> list[Transaction]:
        statement = select(Transaction)
        if transaction_type:
            statement = statement.where(
                Transaction.transaction_type == transaction_type
            )

        if start_date:
            statement = statement.where(Transaction.transaction_date >= start_date)

        if end_date:
            statement = statement.where(Transaction.transaction_date <= end_date)

        if reporting_currency:
            statement = statement.where(
                Transaction.reporting_currency == reporting_currency
            )

        statement = statement.order_by(
            Transaction.transaction_date.desc(),
            Transaction.id.desc(),
        )

        return list(self.session.scalars(statement).all())

    def update(
        self,
        transaction_id: int,
        **updates: object,
    ) -> Transaction | None:
        transaction = self.get_by_id(transaction_id)

        if transaction is None:
            return None

        allowed_fields = {
            "transaction_type",
            "amount",
            "currency",
            "reporting_currency",
            "exchange_rate",
            "transaction_date",
            "description",
            "category_id",
        }

        invalid_fields = set(updates) - allowed_fields

        if invalid_fields:
            raise ValueError(
                f"Unsupported transaction fields: {', '.join(sorted(invalid_fields))}"
            )

        for field, value in updates.items():
            setattr(transaction, field, value)

        self.session.flush()

        return transaction

    def delete(self, transaction_id: int) -> bool:
        transaction = self.get_by_id(transaction_id)

        if transaction is None:
            return False

        self.session.delete(transaction)
        self.session.flush()

        return True
