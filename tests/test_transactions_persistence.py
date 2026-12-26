from decimal import Decimal

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from src.database.connection import Base
from src.database.models import Transaction


@pytest.fixture
def session_factory(tmp_path):
    database_path = tmp_path / "finance_test.db"

    test_engine = create_engine(
        f"sqlite:///{database_path}",
        connect_args={"check_same_thread": False},
    )

    Base.metadata.create_all(bind=test_engine)

    TestSession = sessionmaker(
        bind=test_engine,
        autoflush=False,
        expire_on_commit=False,
    )

    yield TestSession

    test_engine.dispose()


def test_transaction_persists_across_sessions(session_factory):
    first_session = session_factory()

    transaction = Transaction(
        transaction_type="expense",
        amount=Decimal("1250.50"),
        currency="USD",
        reporting_currency="INR",
        exchange_rate=Decimal("83.25000000"),
    )

    first_session.add(transaction)
    first_session.commit()
    transaction_id = transaction.id
    first_session.close()

    second_session = session_factory()

    try:
        retrieved = second_session.get(Transaction, transaction_id)

        assert retrieved is not None
        assert retrieved.amount == Decimal("1250.50")
        assert retrieved.currency == "USD"
        assert retrieved.reporting_currency == "INR"
        assert retrieved.exchange_rate == Decimal("83.25000000")
    finally:
        second_session.close()


@pytest.mark.parametrize(
    "transaction_type, amount, exchange_rate",
    [
        ("transfer", Decimal("100"), Decimal("1")),
        ("expense", Decimal("-100"), Decimal("1")),
        ("income", Decimal("100"), Decimal("0")),
    ],
)
def test_database_rejects_invalid_transactions(
    session_factory,
    transaction_type,
    amount,
    exchange_rate,
):
    session = session_factory()

    transaction = Transaction(
        transaction_type=transaction_type,
        amount=amount,
        currency="INR",
        reporting_currency="INR",
        exchange_rate=exchange_rate,
    )

    session.add(transaction)

    try:
        with pytest.raises(IntegrityError):
            session.commit()
    finally:
        session.rollback()
        session.close()


def test_transaction_query_after_persistence(session_factory):
    session = session_factory()

    session.add_all(
        [
            Transaction(
                transaction_type="income",
                amount=Decimal("50000"),
                currency="INR",
                reporting_currency="INR",
                exchange_rate=Decimal("1"),
            ),
            Transaction(
                transaction_type="expense",
                amount=Decimal("2500"),
                currency="INR",
                reporting_currency="INR",
                exchange_rate=Decimal("1"),
            ),
        ]
    )

    session.commit()

    try:
        transactions = session.scalars(
            select(Transaction).order_by(Transaction.id)
        ).all()

        assert len(transactions) == 2
        assert transactions[0].transaction_type == "income"
        assert transactions[1].transaction_type == "expense"
    finally:
        session.close()
