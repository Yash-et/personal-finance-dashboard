
# Personal Finance Dashboard - Development Roadmap

**Current Version:** 1.0.0  
**Status:** In Development

## Project Objective

A locally hosted personal finance application for recording,
managing, analyzing, and understanding personal finances.

## Technology Stack

- Python 3.12+
- Streamlit
- SQLite
- SQLAlchemy
- Pandas
- Plotly
- Pytest
- Ruff

## Development Milestones

### M1 - Project Foundation
- [x] Initialize Git repository and connect GitHub remote
- [x] Set up Python project structure
- [x] Configure dependencies and development tools
- [x] Configure environment variables and application settings
- [x] Initialize Streamlit application
- [x] Configure SQLAlchemy database connection and session factory
- [x] Add initial application and database tests
- [x] Add architecture and roadmap documentation
- [x] Verify tests, linting, formatting, and application startup
- [x] Push initial foundation to GitHub

**Status:** Complete

### M2 – Database & Transaction Management
- [x] Define SQLAlchemy transaction model
- [x] Add database constraints and monetary precision
- [x] Implement transaction repository (create, read, update, delete)
- [x] Implement transaction service and validation
- [x] Support income and expense transactions
- [x] Preserve original transaction currency and exchange-rate snapshots
- [x] Add unit and integration tests
- [x] Verify database persistence and transaction operations

**Status:** Complete

### M3 - Categories & Financial Dashboard
- [x] Implement category management
- [x] Associate transactions with categories
- [x] Build dashboard summary metrics
- [x] Display income, expenses, and balance
- [x] Add dashboard filters and reporting-currency summaries
- [x] Add tests

**Status:** Complete

### M4 – Financial Analytics
- [x] Implement monthly financial trends
- [x] Add category-wise expense analysis
- [x] Add interactive visualizations
- [x] Add analytics filters and tests

**Status:** Complete

### M5 – Budget Management
- [x] Implement monthly budgets
- [x] Track spending against budgets
- [x] Display budget utilization and remaining amounts
- [x] Add budget tests

**Status:** Complete

### M6 – Data Import & Export
- [x] Implement transaction CSV import
- [x] Validate imported records
- [x] Implement transaction CSV export
- [x] Add import/export tests

**Status:** Complete

### M7 – Integration & QA
- [ ] Integrate all application modules
- [ ] Run full regression suite
- [ ] Verify error handling and edge cases
- [ ] Review application usability and responsiveness

**Status:** Planned

### M8 – Documentation & Release
- [ ] Finalize README and usage instructions
- [ ] Document architecture and configuration
- [ ] Verify clean installation
- [ ] Prepare v1.0.0 release

**Status:** Planned

## V1 Scope Boundaries

Excluded from V1:
- Bank integrations
- Payment processing
- Multi-user authentication
- Cloud synchronization
- AI financial recommendations
- Investment portfolio tracking
- Advanced financial forecasting
