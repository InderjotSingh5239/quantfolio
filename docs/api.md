# Quantfolio REST API Documentation

Base URL: `/api/v1`

All responses follow the unified envelope:
```json
{
  "data": { ... },
  "meta": { "limit": 50, "offset": 0 },
  "error": null,
  "request_id": "c7f4362a-19fa-4d10-98f0-b7370a3d5f94"
}
```

---

## 1. Authentication

All private endpoints require an `Authorization` header with a valid Clerk RS256 JWT bearer token:
```
Authorization: Bearer <clerk_jwt_token>
```
In development or demo mode (`AUTH_DEMO_ENABLED=true`), supplying `Bearer demo-token` resolves to the demo investor account.

### Endpoints:
- `GET /api/v1/me`: Retrieve current authenticated user profile.

---

## 2. Portfolios

- `POST /api/v1/portfolios`: Create an investment portfolio.
  - Body: `{ "name": "Growth Barbell", "base_currency": "USD", "initial_cash": 25000.0 }`
  - Status: `201 Created`
- `GET /api/v1/portfolios`: List portfolios owned by current user.
- `GET /api/v1/portfolios/{id}`: Detailed portfolio summary, valuation, and holdings breakdown.
- `PATCH /api/v1/portfolios/{id}`: Update portfolio name or description.
- `DELETE /api/v1/portfolios/{id}`: Soft delete portfolio (`204 No Content`).
- `POST /api/v1/portfolios/demo/seed`: Seed sample multi-asset portfolio (AAPL, MSFT, NVDA, SPY, QQQ, BTC, ETH, SOL).

---

## 3. Transactions & Holdings

- `POST /api/v1/portfolios/{id}/transactions`: Record atomic buy, sell, deposit, or withdrawal.
  - Body:
    ```json
    {
      "type": "BUY",
      "quantity": 10.0,
      "price": 150.00,
      "fees": 2.00,
      "symbol": "AAPL",
      "asset_type": "stock",
      "notes": "Core tech allocation"
    }
    ```
  - Behavior: Atomically updates holding average-cost basis and cash balance. Returns error `400` if insufficient cash or shares.
- `GET /api/v1/portfolios/{id}/transactions`: List historical transaction ledger (with pagination).
- `GET /api/v1/portfolios/{id}/holdings`: List active positions with real-time mark-to-market prices and unrealized P&L.

---

## 4. Market Data & Instruments

- `GET /api/v1/assets/search?q={query}`: Search instruments across equities, ETFs, and cryptocurrencies.
- `GET /api/v1/assets/{symbol}/quote?asset_type={stock|crypto}`: Real-time price quote, 24h change %, volume.
- `GET /api/v1/assets/{symbol}/prices?days=365&interval=1d`: Normalized historical OHLCV bars.
- `GET /api/v1/assets/market/status`: Connectivity health and session open status for Alpaca and Binance.

---

## 5. Quantitative Analytics

- `GET /api/v1/portfolios/{id}/performance?benchmark=SPY&days=180`: Historical equity curve compared against benchmark.
- `GET /api/v1/portfolios/{id}/metrics`: Statistical risk metrics (Sharpe, Sortino, VaR 95/99, CVaR 95/99, Volatility).
- `GET /api/v1/portfolios/{id}/drawdown`: Historical peak-to-trough underwater drawdown curve.
- `GET /api/v1/portfolios/{id}/allocation`: Asset weight breakdown and Herfindahl-Hirschman Index (HHI).
- `GET /api/v1/portfolios/{id}/health`: Quantfolio 0–100 Health Score with subcomponent ratings.
- `GET /api/v1/portfolios/{id}/correlation`: Pairwise Pearson return correlation matrix.

---

## 6. Optimization & Simulation (Celery Asynchronous)

- `POST /api/v1/optimize`: Queue mathematical optimization task.
  - Body:
    ```json
    {
      "portfolio_id": "...",
      "method": "max_sharpe",
      "min_weight": 0.05,
      "max_weight": 0.40,
      "lookback_days": 252
    }
    ```
  - Response: `202 Accepted` with `job_id`.
- `POST /api/v1/simulate`: Queue Monte Carlo simulation and stress testing task.
  - Body: `{ "portfolio_id": "...", "horizon_days": 90, "num_simulations": 5000 }`
  - Response: `202 Accepted` with `job_id`.
- `GET /api/v1/jobs/{job_id}`: Poll asynchronous job status (`QUEUED`, `RUNNING`, `COMPLETED`, `FAILED`), progress, and results.

---

## 7. Alerts & Guardrails

- `POST /api/v1/portfolios/{id}/alerts`: Create drawdown or volatility alert.
- `GET /api/v1/portfolios/{id}/alerts`: List configured alerts.
- `PATCH /api/v1/alerts/{id}`: Toggle alert active state or change threshold.
- `DELETE /api/v1/alerts/{id}`: Delete alert.
