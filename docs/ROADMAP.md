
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
- [] Verify database persistence and transaction operations

**Status:** In progress

### M3 – Categories & Financial Dashboard
- [ ] Implement category management
- [ ] Associate transactions with categories
- [ ] Build dashboard summary metrics
- [ ] Display income, expenses, and balance
- [ ] Add dashboard filters and reporting-currency summaries
- [ ] Add tests

**Status:** Planned

### M4 – Financial Analytics
- [ ] Implement monthly financial trends
- [ ] Add category-wise expense analysis
- [ ] Add interactive visualizations
- [ ] Add analytics filters and tests

**Status:** Planned

### M5 – Budget Management
- [ ] Implement monthly budgets
- [ ] Track spending against budgets
- [ ] Display budget utilization and remaining amounts
- [ ] Add budget tests

**Status:** Planned

### M6 – Data Import & Export
- [ ] Implement transaction CSV import
- [ ] Validate imported records
- [ ] Implement transaction CSV export
- [ ] Add import/export tests

**Status:** Planned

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
