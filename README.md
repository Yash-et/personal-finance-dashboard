# Personal Finance Dashboard

A locally hosted personal finance management and analytics dashboard built with Python, Streamlit, and SQLite.

Track income and expenses, manage categories, monitor monthly budgets, analyze spending patterns, and import or export transactions through CSV.

## Features

- **Transaction Management:** Create, view, edit, and delete income and expense transactions.
- **Category Management:** Organize transactions by category.
- **Financial Dashboard:** View income, expenses, and balance summaries.
- **Financial Analytics:** Explore monthly financial trends and category-wise expenses.
- **Budget Management:** Set monthly budgets and monitor spending progress.
- **CSV Import & Export:** Import transactions with validation and export transaction records.
- **Multi-Currency Support:** Preserve original transaction currencies and exchange-rate snapshots while supporting a configurable reporting currency.
- **Local Data Storage:** Store financial records persistently in SQLite.

## Technology Stack

| Component | Technology |
|---|---|
| Language | Python 3.12+ |
| Interface | Streamlit |
| Database | SQLite |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Data Processing | Pandas |
| Visualization | Plotly |
| Testing | Pytest |
| Code Quality | Ruff |

## Project Structure

```text
personal-finance-dashboard/
├── app.py
├── src/
│   ├── core/
│   ├── database/
│   ├── services/
│   ├── analytics/
│   ├── components/
│   └── pages/
├── migrations/
├── tests/
├── docs/
│   ├── ARCHITECTURE.md
│   └── ROADMAP.md
├── assets/
├── data/
├── .env.example
├── requirements.txt
├── pyproject.toml
└── alembic.ini
```

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/Yash-et/personal-finance-dashboard.git
cd personal-finance-dashboard
```

### 2. Create a virtual environment

**Windows PowerShell:**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**Linux / macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

Copy the example configuration:

**Windows PowerShell:**

```powershell
Copy-Item .env.example .env
```

**Linux / macOS:**

```bash
cp .env.example .env
```

Default configuration:

```env
APP_NAME=Personal Finance Dashboard
APP_ENV=development
DEFAULT_CURRENCY=INR
DATABASE_URL=sqlite:///data/finance.db
```

Adjust the settings in `.env` if required.

### 5. Initialize the database

Apply the database migrations:

```bash
alembic upgrade head
```

### 6. Run the application

```bash
streamlit run app.py
```

Streamlit will provide the local application URL in the terminal.

## Configuration

| Variable | Description | Default |
|---|---|---|
| `APP_NAME` | Application name | Personal Finance Dashboard |
| `APP_ENV` | Application environment | development |
| `DEFAULT_CURRENCY` | Default reporting currency | INR |
| `DATABASE_URL` | SQLAlchemy database connection URL | sqlite:///data/finance.db |

## Multi-Currency Handling

The application supports transactions in different currencies.

- Original transaction amounts and currencies are retained.
- Each transaction stores its reporting currency and exchange-rate snapshot.
- Converted amounts are calculated using the stored exchange rate.
- Financial calculations use Python `Decimal` for monetary precision.
- Transactions with different reporting currencies are not directly aggregated.

**Note:** V1 uses manually supplied exchange rates. It does not include live exchange-rate integration.

## Running Tests

Run the complete test suite:

```bash
pytest -v
```

Run code-quality checks:

```bash
ruff check .
```

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Development Roadmap](docs/ROADMAP.md)

## V1 Scope

The initial release focuses on local personal finance management.
Screenshots of the work will be shared soon.

The following are outside the scope of V1:

- Bank integrations
- Payment processing
- Multi-user authentication
- Cloud synchronization
- AI financial recommendations
- Investment portfolio tracking
- Advanced financial forecasting

## Data and Privacy

Financial records are stored locally in the configured SQLite database. The default database location is `data/finance.db`.

Keep your database and `.env` file private. Back up your database regularly.

## License

This project is licensed under the MIT License.
See the [LICENSE](LICENSE) file for details.
