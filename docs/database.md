# Quantfolio Database Architecture & Schema Design

Quantfolio combines relational transaction management in PostgreSQL with specialized time-series hypertable partitioning via TimescaleDB.

---

## 1. Relational Entity Relationship Diagram

```
+---------------+        1:N       +-------------------+        1:N       +-------------------+
|     User      |----------------->|     Portfolio     |----------------->|    Transaction    |
+---------------+                  +-------------------+                  +-------------------+
        |                                    |                                      |
        | 1:N                                | 1:N                                  | N:1
        v                                    v                                      v
+---------------+                  +-------------------+                  +-------------------+
|      Job      |                  |      Holding      |----------------->|       Asset       |
+---------------+                  +-------------------+       N:1        +-------------------+
        |                                    |                                      |
        | 1:N                                | 1:N                                  | 1:N
        v                                    v                                      v
+---------------+                  +-------------------+                  +-------------------+
|     Alert     |                  | PortfolioSnapshot |                  |     PriceBar      |
+---------------+                  +-------------------+                  +-------------------+
```

---

## 2. Table Specifications

### 1. `users`
- `id` (`VARCHAR(36)`, PK): UUID identifier.
- `email` (`VARCHAR(255)`, UNIQUE, INDEXED): User primary email.
- `auth_provider_id` (`VARCHAR(255)`, UNIQUE, INDEXED): Clerk subject identity (`sub`).
- `created_at`, `updated_at` (`TIMESTAMPTZ`): UTC audit timestamps.

### 2. `portfolios`
- `id` (`VARCHAR(36)`, PK): UUID.
- `user_id` (`VARCHAR(36)`, FK -> `users.id` ON DELETE CASCADE, INDEXED): Owner reference.
- `name` (`VARCHAR(255)`): Portfolio label.
- `base_currency` (`VARCHAR(10)`): Default `"USD"`.
- `description` (`TEXT`, NULLABLE): Investment strategy notes.
- `cash` (`NUMERIC(18, 4)`): Uninvested cash balance.
- `is_active` (`BOOLEAN`): Soft deletion flag.

### 3. `assets`
- `id` (`VARCHAR(36)`, PK): UUID.
- `symbol` (`VARCHAR(20)`, INDEXED): Instrument ticker symbol (e.g. `AAPL`, `BTC`, `SPY`).
- `name` (`VARCHAR(255)`): Asset description.
- `asset_type` (`ENUM`): `STOCK`, `ETF`, `CRYPTO`.
- `exchange` (`VARCHAR(50)`): Exchange or marketplace name (`NASDAQ`, `NYSE`, `CRYPTO`).
- `currency` (`VARCHAR(10)`): Base quotation currency.
- `metadata_json` (`JSON`): Supplemental sector, industry, and provider tags.
- Unique Constraint: `(symbol, exchange, asset_type)`.

### 4. `holdings`
- `id` (`VARCHAR(36)`, PK): UUID.
- `portfolio_id` (`VARCHAR(36)`, FK -> `portfolios.id` ON DELETE CASCADE, INDEXED).
- `asset_id` (`VARCHAR(36)`, FK -> `assets.id` ON DELETE RESTRICT, INDEXED).
- `quantity` (`NUMERIC(18, 8)`): Total units held (supporting fractional crypto shares).
- `average_cost` (`NUMERIC(18, 4)`): Volume-weighted cost basis per share.
- `current_price` (`NUMERIC(18, 4)`): Latest valuation price.
- `current_value` (`NUMERIC(18, 4)`): `quantity * current_price`.
- `unrealized_pnl` (`NUMERIC(18, 4)`): `current_value - (quantity * average_cost)`.
- `unrealized_pnl_percent` (`NUMERIC(10, 4)`): Percentage return on position.
- Unique Constraint: `(portfolio_id, asset_id)`.

### 5. `transactions`
- `id` (`VARCHAR(36)`, PK): UUID.
- `portfolio_id` (`VARCHAR(36)`, FK -> `portfolios.id` ON DELETE CASCADE, INDEXED).
- `asset_id` (`VARCHAR(36)`, NULLABLE, FK -> `assets.id` ON DELETE RESTRICT, INDEXED).
- `type` (`ENUM`): `BUY`, `SELL`, `DEPOSIT`, `WITHDRAWAL`, `DIVIDEND`.
- `quantity` (`NUMERIC(18, 8)`): Transacted units.
- `price` (`NUMERIC(18, 4)`): Unit execution price.
- `fees` (`NUMERIC(18, 4)`): Commission / network fees.
- `currency` (`VARCHAR(10)`): Transaction currency.
- `timestamp` (`TIMESTAMPTZ`, INDEXED): Execution timestamp.
- Index: `(portfolio_id, timestamp DESC)`.

### 6. `price_bars` (TimescaleDB Hypertable)
- `asset_id` (`VARCHAR(36)`, FK -> `assets.id` ON DELETE CASCADE).
- `timestamp` (`TIMESTAMPTZ`, INDEXED).
- `interval` (`VARCHAR(10)`): Bar aggregation interval (e.g. `"1d"`, `"1h"`).
- `open`, `high`, `low`, `close` (`NUMERIC(18, 4)`): OHLC valuations.
- `volume` (`NUMERIC(24, 4)`): Period volume.
- `provider` (`VARCHAR(50)`): Ingested feed source (`"alpaca"`, `"binance"`, etc.).
- Primary Key: `(asset_id, timestamp, interval)`.

---

## 3. TimescaleDB Partitioning & Performance

In PostgreSQL environments with the TimescaleDB extension, the `price_bars` table is converted into a hypertable:

```sql
SELECT create_hypertable('price_bars', 'timestamp', if_not_exists => TRUE);
```

This partitions price history into discrete chunk intervals (typically 7 days), delivering:
- Up to 10x faster range queries for rolling historical analytics.
- Automated chunk-level data compression.
- Transparent SQL compatibility with standard SQLAlchemy queries.

In environments without TimescaleDB (e.g. standard local SQLite or plain PostgreSQL), the table acts as a standard relational table with an optimized composite index on `(asset_id, timestamp DESC)`.

---

## 4. Money and Precision Types

Binary floating-point arithmetic (`float` / `double precision`) is strictly prohibited for monetary balances.
- **Cash, Prices, and Cost Basis**: Represented using `NUMERIC(18, 4)`.
- **Quantities (Crypto & Fractional Shares)**: Represented using `NUMERIC(18, 8)`.
- **Statistical Analytics (Standard Deviation, Eigenvalues, Covariance)**: Cast into NumPy `float64` vectors within the quantitative engine and sanitized before serialization.
