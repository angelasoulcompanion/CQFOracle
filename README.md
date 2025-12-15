# CQFOracle - Quantitative Finance Platform

> A comprehensive quantitative finance platform built with Python and React, designed for portfolio analysis, risk management, and derivatives pricing.

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-19-blue.svg)](https://react.dev)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.9-blue.svg)](https://typescriptlang.org)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15+-blue.svg)](https://postgresql.org)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## Overview

CQFOracle is a full-stack quantitative finance platform that provides tools for:

- **Portfolio Management** - Create and manage investment portfolios with real-time tracking
- **Modern Portfolio Theory (MPT)** - Optimize portfolios using mean-variance optimization
- **Risk Analytics** - Calculate VaR, CVaR, and stress test scenarios
- **Options Pricing** - Black-Scholes, binomial trees, and Monte Carlo methods
- **Fixed Income** - Bond valuation, duration, convexity, and yield curve analysis
- **Factor Models** - Fama-French, CAPM, and multi-factor regression analysis

---

## Features

### Core Modules

| Module | Description | Status |
|--------|-------------|--------|
| **Portfolio Management** | CRUD operations, holdings tracking, transactions | ✅ Complete |
| **Modern Portfolio Theory** | Efficient frontier, optimization, correlation analysis | ✅ Complete |
| **Market Data** | Yahoo Finance integration, real-time price fetching | ✅ Complete |
| **Risk Management** | VaR, CVaR, stress testing, scenario analysis | 🚧 In Progress |
| **Options Pricing** | Black-Scholes, Greeks calculation | 🚧 In Progress |
| **Fixed Income** | Bond valuation, yield curves | 📋 Planned |
| **Monte Carlo** | Price simulation, risk simulation | 📋 Planned |
| **Factor Models** | CAPM, Fama-French 3/5 factors | 📋 Planned |

### Technical Features

- **Live Risk-Free Rates** - Auto-fetch US Treasury Bill rates from Yahoo Finance
- **Efficient Frontier Visualization** - Interactive charts with optimal portfolios
- **Correlation Heatmaps** - Asset correlation analysis
- **Dark Mode UI** - Modern, professional interface
- **RESTful API** - Well-documented FastAPI backend

---

## Tech Stack

### Backend
- **Framework**: FastAPI 0.104+
- **Database**: PostgreSQL 15+ with asyncpg
- **Data Science**: NumPy, SciPy, Pandas
- **Optimization**: CVXPY for convex optimization
- **Market Data**: yfinance for Yahoo Finance integration

### Frontend
- **Framework**: React 19 with TypeScript
- **Build Tool**: Vite 7
- **Styling**: TailwindCSS 4
- **Charts**: Recharts, Lightweight Charts
- **State Management**: Zustand
- **HTTP Client**: Axios with React Query

---

## Project Structure

```
CQFOracle/
├── backend/
│   ├── api/
│   │   └── routes/
│   │       ├── assets.py       # Asset management
│   │       ├── portfolios.py   # Portfolio CRUD
│   │       ├── mpt.py          # MPT optimization
│   │       ├── rates.py        # Risk-free rates
│   │       └── market.py       # Market data
│   ├── core/
│   │   └── entities/           # Pydantic models
│   ├── config.py               # Configuration
│   ├── database.py             # DB connection
│   └── main.py                 # FastAPI app
│
├── frontend/
│   ├── src/
│   │   ├── api/                # API client functions
│   │   ├── components/
│   │   │   ├── charts/         # Chart components
│   │   │   ├── common/         # Shared components
│   │   │   ├── layout/         # Layout components
│   │   │   └── market/         # Market components
│   │   ├── pages/
│   │   │   ├── Dashboard.tsx
│   │   │   ├── Portfolios.tsx
│   │   │   ├── PortfolioDetail.tsx
│   │   │   ├── Assets.tsx
│   │   │   ├── MPTAnalysis.tsx
│   │   │   ├── WatchList.tsx
│   │   │   └── Market.tsx
│   │   ├── store/              # Zustand stores
│   │   └── types/              # TypeScript types
│   └── package.json
│
└── database/
    └── schema.sql              # Complete DB schema
```

---

## Getting Started

### Prerequisites

- Python 3.11+
- Node.js 20+
- PostgreSQL 15+

### Backend Setup

```bash
# Navigate to backend
cd backend

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up database
createdb cqforacle
psql -d cqforacle -f ../database/schema.sql

# Run the server
uvicorn main:app --reload --port 8000
```

### Frontend Setup

```bash
# Navigate to frontend
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev
```

### Access the Application

- **Frontend**: http://localhost:5173
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

---

## API Endpoints

### Portfolios
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/portfolios` | List all portfolios |
| GET | `/api/portfolios/{id}` | Get portfolio with holdings |
| POST | `/api/portfolios` | Create portfolio |
| PUT | `/api/portfolios/{id}` | Update portfolio |
| DELETE | `/api/portfolios/{id}` | Soft delete portfolio |

### Holdings
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/portfolios/{id}/holdings` | Get portfolio holdings |
| POST | `/api/portfolios/{id}/holdings` | Add/update holding |
| PUT | `/api/portfolios/{id}/holdings/{asset_id}` | Update holding weight |
| DELETE | `/api/portfolios/{id}/holdings/{asset_id}` | Remove holding |

### MPT Analysis
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/mpt/{id}/current-metrics` | Get current portfolio metrics |
| POST | `/api/mpt/{id}/optimize` | Optimize portfolio weights |
| POST | `/api/mpt/{id}/efficient-frontier` | Calculate efficient frontier |
| POST | `/api/mpt/{id}/correlation` | Get correlation matrix |

### Market Data
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/rates/risk-free` | Get risk-free rates (US/Thai) |
| POST | `/api/rates/risk-free/refresh` | Refresh live rates |

---

## Database Schema

The platform uses a comprehensive schema with 34 tables covering:

- **Core**: Assets, Portfolios, Holdings, Prices, Transactions
- **MPT**: Optimization results, Efficient frontier, Correlations
- **Options**: Contracts, Valuations, Greeks
- **Fixed Income**: Bonds, Valuations, Yield curves
- **Risk**: VaR calculations, Stress tests, Scenarios
- **Monte Carlo**: Simulations, Results, Paths
- **Factor Models**: Definitions, Returns, Exposures
- **Time Series**: Models, Forecasts, Volatility

See [database/schema.sql](database/schema.sql) for the complete schema.

---

## Screenshots

*Coming soon*

---

## Roadmap

### Phase 1: Core Platform (Current)
- [x] Portfolio management
- [x] Asset management
- [x] Market data integration
- [x] MPT optimization
- [x] Risk-free rate fetching

### Phase 2: Risk Analytics
- [ ] Value at Risk (VaR)
- [ ] Conditional VaR (CVaR)
- [ ] Stress testing
- [ ] Scenario analysis

### Phase 3: Derivatives
- [ ] Options pricing models
- [ ] Greeks calculation
- [ ] Implied volatility

### Phase 4: Advanced Analytics
- [ ] Factor models
- [ ] Monte Carlo simulation
- [ ] Time series forecasting

---

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## Acknowledgments

- Built with insights from the CQF (Certificate in Quantitative Finance) curriculum
- Market data provided by Yahoo Finance
- Optimization powered by CVXPY

---

## Author

**Angela** (github.com/angelasoulcompanion)

*A quantitative finance platform crafted with precision and care.*
