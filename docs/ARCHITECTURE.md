
# Architecture - Personal Finance Dashboard

## 1. Architecture Overview

The application follows a modular architecture separating:

- User interface
- Business logic
- Database access
- Financial analytics

## 2. Technology Stack

| Layer | Technology |
|---|---|
| Interface | Streamlit |
| Language | Python |
| Database | SQLite |
| ORM | SQLAlchemy |
| Data Processing | Pandas |
| Visualization | Plotly |
| Testing | Pytest |
| Code Quality | Ruff |

## 3. Application Structure

- `app.py`: Application entry point.
- `src/core/`: Configuration and constants.
- `src/database/`: Database connection, models and repositories.
- `src/services/`: Business logic and validation.
- `src/analytics/`: Financial calculations and analysis.
- `src/components/`: Reusable UI components.
- `src/pages/`: Application pages.
- `tests/`: Automated tests.
- `docs/`: Project documentation.
- `assets/`: Static application resources.
- `data/`: Local database storage.

## 4. Architectural Responsibilities

### Presentation Layer
Streamlit pages and reusable components handle user interaction.

### Service Layer
Services implement transaction management, category operations,
budget calculations and data import/export.

### Data Access Layer
Repositories manage database queries through SQLAlchemy.

### Database Layer
SQLite provides persistent local storage.

### Analytics Layer
Financial calculations and aggregations are separated from UI code.

## 5. Multi-Currency Design

- Transactions retain their original currency.
- A configurable reporting currency is supported.
- Currency conversion uses stored exchange-rate snapshots.
- Monetary calculations use Python Decimal.
- Different currencies must not be directly aggregated.

## 6. Data Storage

The application uses a local SQLite database.

Database location:
`data/finance.db`

Database initialization and session management are centralized
in `src/database/connection.py`.

## 7. Testing Strategy

- Unit tests for services and financial calculations.
- Repository tests for database operations.
- Integration tests for complete workflows.
- Application regression testing.

## 8. V1 Design Principles

- Modular implementation.
- Clear separation of responsibilities.
- Reliable monetary calculations.
- Input validation and error handling.
- Local-first data persistence.
- Practical and maintainable scope.
