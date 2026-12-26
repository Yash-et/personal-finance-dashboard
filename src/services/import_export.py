
import csv
import io
from datetime import date
from decimal import Decimal, InvalidOperation

from sqlalchemy.orm import Session

from src.database.models import Category
from src.services.transactions import TransactionService


class ImportExportService:
    CSV_COLUMNS = [
        "transaction_type",
        "amount",
        "currency",
        "reporting_currency",
        "exchange_rate",
        "transaction_date",
        "description",
        "category",
    ]

    def __init__(self, session: Session) -> None:
        self.session = session
        self.transaction_service = TransactionService(session)

    def export_transactions(self) -> str:
        transactions = self.transaction_service.list_transactions()

        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=self.CSV_COLUMNS)
        writer.writeheader()

        for transaction in transactions:
            writer.writerow(
                {
                    "transaction_type": transaction.transaction_type,
                    "amount": str(transaction.amount),
                    "currency": transaction.currency,
                    "reporting_currency": transaction.reporting_currency,
                    "exchange_rate": str(transaction.exchange_rate),
                    "transaction_date": transaction.transaction_date.isoformat(),
                    "description": transaction.description or "",
                    "category": (
                        transaction.category.name
                        if transaction.category
                        else ""
                    ),
                }
            )

        return output.getvalue()

    def import_transactions(self, csv_content: str) -> int:
        reader = csv.DictReader(io.StringIO(csv_content))

        if not reader.fieldnames:
            raise ValueError("CSV file is empty or missing headers.")

        if set(reader.fieldnames) != set(self.CSV_COLUMNS):
            raise ValueError(
                "CSV must contain exactly these columns: "
                + ", ".join(self.CSV_COLUMNS)
            )

        rows = list(reader)

        if not rows:
            raise ValueError("CSV file contains no transaction records.")

        prepared_transactions = []

        for row_number, row in enumerate(rows, start=2):
            try:
                category_name = (row["category"] or "").strip()
                category_id = None

                if category_name:
                    category = self.session.query(Category).filter_by(
                        name=category_name,
                        category_type=row["transaction_type"].strip().lower(),
                    ).first()

                    if category is None:
                        raise ValueError(
                            f"Category '{category_name}' does not exist "
                            "for this transaction type."
                        )

                    category_id = category.id

                prepared_transactions.append(
                    {
                        "transaction_type": row["transaction_type"],
                        "amount": Decimal(row["amount"]),
                        "currency": row["currency"],
                        "reporting_currency": row["reporting_currency"],
                        "exchange_rate": Decimal(row["exchange_rate"]),
                        "transaction_date": date.fromisoformat(
                            row["transaction_date"]
                        ),
                        "description": row["description"] or None,
                        "category_id": category_id,
                    }
                )

            except (ValueError, InvalidOperation, KeyError) as error:
                raise ValueError(
                    f"Invalid CSV data on row {row_number}: {error}"
                ) from error

        try:
            for row_number, transaction in enumerate(
                prepared_transactions, start=2
            ):
                try:
                    transaction_type = self.transaction_service._validate_type(
                        transaction["transaction_type"]
                    )
                    category_id = self.transaction_service._validate_category(
                        transaction["category_id"],
                        transaction_type,
                    )

                    validated = {
                        "transaction_type": transaction_type,
                        "amount": self.transaction_service._validate_amount(
                            transaction["amount"]
                        ),
                        "currency": self.transaction_service._validate_currency(
                            transaction["currency"]
                        ),
                        "reporting_currency": (
                            self.transaction_service._validate_currency(
                                transaction["reporting_currency"]
                            )
                        ),
                        "exchange_rate": (
                            self.transaction_service._validate_exchange_rate(
                                transaction["exchange_rate"]
                            )
                        ),
                        "transaction_date": (
                            self.transaction_service._validate_date(
                                transaction["transaction_date"]
                            )
                        ),
                        "description": (
                            self.transaction_service._validate_description(
                                transaction["description"]
                            )
                        ),
                        "category_id": category_id,
                    }

                    self.transaction_service.repository.create(**validated)

                except ValueError as error:
                    raise ValueError(
                        f"Invalid CSV data on row {row_number}: {error}"
                    ) from error

            self.session.commit()
            return len(prepared_transactions)

        except Exception:
            self.session.rollback()
            raise
