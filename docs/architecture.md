# Quantfolio Architecture Documentation

Quantfolio is an institutional-grade Stock & Cryptocurrency Portfolio Intelligence Platform architected as a clean modular monolith, designed with strict boundaries separating market data ingestion, transactional portfolio accounting, quantitative analytics, and asynchronous background compute.

---

## 1. System Topology

```
                                  INTERNET
                                      |
                      +---------------+---------------+
                      |                               |
                      v                               v
             VERCEL (Production)              RENDER (Production)
              Next.js 14 Frontend               FastAPI Backend
              (App Router / TS)                 (Async ASGI Engine)
                      |                               |
                      +---------- HTTPS / REST -------+
                                                      |
                                     +----------------+----------------+
                                     |                |                |
                                     v                v                v
                                PostgreSQL        Redis 7        Celery Workers
                               + TimescaleDB    (Cache/Broker)   (Async Jobs)
                                     |                                 |
                                     +---------------------------------+
                                                      |
                                            External Market APIs
                                       (Alpaca / Binance / Polygon)
```

---

## 2. Separation of Data Concerns

Quantfolio deliberately segregates state into three distinct classifications:

1. **Market Time-Series Data (`TimescaleDB`)**:
   - Ingested dynamically via provider adapters (`AlpacaProvider`, `BinanceProvider`, `PolygonProvider`, `SandboxProvider`).
   - Stored in the `price_bars` hypertable partitioned by time with composite primary key `(asset_id, timestamp, interval)`.
   - Never coupled to proprietary external API payloads; normalized strictly into internal `MarketBar` schemas.

2. **Transactional Financial State (`PostgreSQL`)**:
   - Users, portfolios, assets, transactions, holdings, and portfolio snapshots.
   - Enforces exact monetary accounting via `Numeric(18, 4)` and `Numeric(18, 8)` to prevent floating-point inaccuracies.
   - Every BUY/SELL/DEPOSIT transaction atomically updates holding quantities and average-cost basis within a rollback-guaranteed database transaction.

3. **Computed Intelligence & Job State (`Redis & PostgreSQL`)**:
   - Asynchronous CVXPY portfolio optimizations and Monte Carlo simulations.
   - Transient job state, progress percentage, and results cached in Redis and persisted in the `jobs` database table.

---

## 3. Data Flow Architecture

### Market Data Flow:
```
External API (Alpaca / Binance)
  --> Provider Adapter (BaseMarketProvider)
  --> Schema Validation & Decimal Normalization
  --> Deduplication & Conflict Handling
  --> TimescaleDB (price_bars) + Redis Cache (30s TTL)
  --> Quant Engine
  --> REST API JSON Response
  --> Next.js Dashboard Visualizations
```

### Transaction Execution Flow:
```
User (Next.js Modal)
  --> FastAPI Route Handler (/api/v1/portfolios/{id}/transactions)
  --> JWT Identity Verification & Ownership Check (user_id == current_user.id)
  --> TransactionService.execute_transaction()
  --> Atomic Database Transaction:
        1. Validate non-negative quantities & prices
        2. Check cash solvency (prevent overdrafts)
        3. Recalculate average-cost basis (BUY) or preserve basis (SELL)
        4. Debit / credit cash ledger
        5. Record Transaction record
        6. Compute updated holding valuation & equity snapshot
  --> Commit to Database
  --> Broadcast Success
```

### Asynchronous Heavy Compute Flow:
```
Next.js Client
  --> POST /api/v1/optimize or /api/v1/simulate
  --> FastAPI creates Job entity (status = QUEUED)
  --> Dispatches task to Celery Queue via Redis
  --> Celery Background Worker executes CVXPY solver / Monte Carlo engine
  --> Worker persists result and sets status = COMPLETED (progress = 100%)
  --> Frontend polls /api/v1/jobs/{job_id} until completed
  --> Displays Efficient Frontier scatter plot / Fan chart
```

---

## 4. Technology Selection Rationale

| Layer | Technology | Engineering Rationale |
| :--- | :--- | :--- |
| **API Framework** | FastAPI 0.110+ | High-throughput asynchronous ASGI, native Pydantic v2 validation, automated OpenAPI docs. |
| **Database** | PostgreSQL 15 + TimescaleDB | ACID guarantees for accounting ledger combined with time-series hypertables for millions of OHLCV bars. |
| **Task Queue** | Celery 5.3+ & Redis 7 | Render-native background worker architecture preventing CPU-heavy optimization/simulation from blocking HTTP requests. |
| **Quant Engine** | NumPy, SciPy, CVXPY | Standardized convex optimization (CLARABEL solver) with customized positive semi-definite covariance regularization. |
| **Frontend** | Next.js 14 App Router | React Server Components, TypeScript type safety, Tailwind CSS dark fintech design system. |
| **Data Fetching** | TanStack Query | Automated stale-while-revalidate caching, request deduplication, and optimistic updates. |
| **Observability** | Structlog, Prometheus, Sentry | Production JSON log formatting, telemetry metric collection, and unhandled exception alerts. |
