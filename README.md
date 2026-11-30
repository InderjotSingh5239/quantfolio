# QUANTFOLIO

> **Professional Stock & Cryptocurrency Portfolio Intelligence Platform**

[![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688.svg)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-14_App_Router-black.svg)](https://nextjs.org/)
[![CVXPY](https://img.shields.io/badge/CVXPY-1.5+-red.svg)](https://www.cvxpy.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15+-336791.svg)](https://www.postgresql.org/)
[![TimescaleDB](https://img.shields.io/badge/TimescaleDB-Hypertable-FDB515.svg)](https://www.timescale.com/)
[![Celery](https://img.shields.io/badge/Celery-5.3+-37814A.svg)](https://docs.celeryq.dev/)
[![Redis](https://img.shields.io/badge/Redis-7-DC382D.svg)](https://redis.io/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

Quantfolio is an institutional-grade SaaS financial intelligence platform designed for individual quantitative investors, multi-asset portfolio managers, and digital asset traders. It delivers double-entry portfolio accounting, real-time market data ingestion, quantitative risk intelligence, Markowitz convex optimization, and Monte Carlo scenario stress testing for equities and cryptocurrencies.

---

## 🏛️ System Architecture

```
                                  USER BROWSER
                                       │
                      ┌────────────────┴────────────────┐
                      ▼                                 ▼
             VERCEL (Production)               RENDER (Production)
              Next.js 14 Frontend               FastAPI Backend
           (App Router / Tailwind)             (Async ASGI Engine)
                      │                                 │
                      └─────────── HTTPS / REST ────────┘
                                                        │
                                    ┌───────────────────┼───────────────────┐
                                    ▼                   ▼                   ▼
                                PostgreSQL           Redis 7          Celery Workers
                               + TimescaleDB       (Broker/Cache)     (Async Compute)
                               (Ledger & Bars)                              │
                                    │                                       │
                                    └───────────────────┬───────────────────┘
                                                        ▼
                                               Market Data Providers
                                            (Alpaca / Binance / Sandbox)
```

---

## ⚡ Core Capabilities

- **Double-Entry Portfolio Accounting**:
  - Exact decimal arithmetic (`Numeric(18, 4)` and `Numeric(18, 8)`) eliminating binary floating-point errors.
  - Automatic average-cost basis updates on BUY orders; preservation of cost basis on SELL orders.
  - Atomic database transactions with strict balance overdraft protection.
- **Resilient Market Data Ingestion**:
  - Unified `MarketDataProvider` abstraction integrating Alpaca (Equities & Crypto) and Binance (24/7 Crypto REST).
  - High-fidelity calibrated **Sandbox fallback engine** ensuring zero crashes when external API keys are omitted.
  - TimescaleDB hypertable persistence for sub-millisecond historical price bar queries.
- **Quantitative Risk & Analytics Studio**:
  - Annualized Volatility, Sharpe Ratio, Sortino Ratio, Historical VaR (95% & 99%), Parametric VaR, and CVaR (Expected Shortfall).
  - Benchmark comparison (SPY, QQQ, BTC) with Beta and Tracking Error metrics.
  - Historical peak-to-trough underwater drawdown curves.
  - Pairwise Pearson return correlation heatmap.
- **Mathematical Optimization Engine (CVXPY)**:
  - Convex quadratic programming solved via `CLARABEL`.
  - Solves for Global Minimum Variance, Tangency Maximum Sharpe, Mean-Variance Target Return, and Equal Risk Contribution (Risk Parity).
  - Markowitz Efficient Frontier generator sweeping 30 Pareto-optimal risk tiers.
  - Actionable rebalancing trade recommendations (shares to buy/sell with dollar deltas).
- **Monte Carlo Simulation & Stress Testing**:
  - Vectorized Geometric Brownian Motion generating 5,000+ stochastic price trajectories.
  - Percentile projection fan charts (5th, 25th, 50th median, 75th, 95th percentiles).
  - Terminal probability of loss and profit target attainment distributions.
  - Macroeconomic stress test matrix (Equity Correction -10%, Bear Market -20%, Crypto Winter -30%, Black Swan Crash -50%, Stagflation Shock).
- **Quantfolio Portfolio Health Score (0–100)**:
  - Proprietary multi-factor health index synthesizing Diversification (HHI), Concentration Risk, Volatility / Drawdown, and Risk-Adjusted Return.
- **Asynchronous Task Architecture**:
  - Celery background workers backed by Redis for long-running mathematical operations without blocking HTTP requests.
- **Production-Ready Dark Fintech UX**:
  - Next.js 14 App Router, TypeScript, Tailwind CSS, Lucide icons, and Recharts high-precision financial charting.

---

## 🚀 Quickstart Guide

### Option 1: Docker Compose (All-in-One)

Launch the complete stack (TimescaleDB, Redis, FastAPI backend, Celery worker, and Next.js frontend):

```bash
docker compose up --build
```

Access the applications:
- **Frontend Dashboard**: `http://localhost:3000`
- **Backend Swagger API**: `http://localhost:8000/docs`
- **Prometheus Metrics**: `http://localhost:8000/metrics`

---

### Option 2: Local Development Setup

#### 1. Backend:
```bash
# Navigate to backend and create Python 3.11 virtual environment
cd backend
py -3.11 -m venv .venv

# Activate virtual environment (Windows Powershell)
.\.venv\Scripts\Activate.ps1

# Install locked production dependencies
pip install -r requirements.txt

# Start backend development server
uvicorn app.main:app --reload --port 8000
```

#### 2. Frontend:
```bash
# Navigate to frontend and install dependencies
cd frontend
npm install

# Start Next.js development server
npm run dev
```

Visit `http://localhost:3000` to interact with the platform.

---

## 🧪 Automated Testing

Quantfolio includes 29 rigorous unit tests, generative property-based tests (Hypothesis), financial accounting assertions, and API security checks:

```bash
cd backend
.\.venv\Scripts\pytest -v tests
```

### Property-Based Invariants Verified:
- Underwater drawdown is strictly non-positive ($\forall t, \text{DD}_t \le 0.0$).
- Drawdown for non-negative equity curves cannot fall below $-1.0$ ($-100\%$).
- Portfolio optimization weights sum to $1.0 \pm 10^{-3}$ and long-only weights are non-negative.
- No `NaN` or `Infinity` values are emitted from any statistical quant formula.

---

## ☁️ Production Deployment

### Backend on Render:
Quantfolio includes a turnkey [`render.yaml`](render.yaml) blueprint:
1. Connect your repository in Render.
2. Select **Blueprints** and target `render.yaml`.
3. Render automatically provisions the web service, background worker, managed PostgreSQL database, and Redis.

### Frontend on Vercel:
1. Import the `frontend/` directory into Vercel.
2. Configure `NEXT_PUBLIC_API_URL` to point to your deployed Render web service.
3. Deploy!

---

## 📖 In-Depth Documentation

- [System Architecture](docs/architecture.md): Topology, data flows, and technology rationale.
- [Database Architecture](docs/database.md): Entity specifications, TimescaleDB hypertables, and decimal precision.
- [API Reference](docs/api.md): Complete REST endpoint documentation and error contracts.
- [Quantitative Engine](docs/quant.md): Mathematical derivations, optimization models, and health score algorithm.
- [Deployment Guide](docs/deployment.md): Detailed instructions for Docker Compose, Render, and Vercel.
- [Security & Tenancy](docs/security.md): Clerk JWT verification, SQL tenancy boundaries, and secret protection.
- [Testing & Verification](docs/testing.md): Pytest, Hypothesis property invariants, and accounting checks.

---

## 📄 License

MIT License. Designed and engineered for institutional-grade portfolio intelligence.
