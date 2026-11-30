# Quantfolio Security & Tenancy Model

Quantfolio is engineered to institutional SaaS security standards, enforcing strict tenant isolation, cryptographic signature verification, and defense-in-depth protection.

---

## 1. Authentication & JWT Verification

- **Clerk Integration**: Quantfolio verifies RS256 JWT tokens using Clerk's public JSON Web Key Set (`JWKS`).
- **Cryptographic Validation**:
  - Validates cryptographic signature against Clerk's cached public key.
  - Verifies token expiration (`exp`) and issuer claims (`iss`).
  - Extracts the verified subject claim (`sub`) as `current_user.auth_provider_id`.
- **Zero Frontend Trust**:
  - The API never accepts `user_id` as a client-provided parameter in headers, query parameters, or JSON payloads for authorization decisions.
  - User identity is exclusively resolved from the validated cryptographically signed JWT token.

---

## 2. Multi-Tenant Cross-User Isolation

Every database query accessing user assets enforces tenancy at the SQL layer:

```python
# Guaranteed isolation in every query
select(Portfolio).where(and_(Portfolio.id == portfolio_id, Portfolio.user_id == current_user.id))
```

- If User A attempts to view, edit, or delete a portfolio owned by User B, the query returns `None` and raises an HTTP `404 Not Found` or `403 Forbidden` error.
- Verified in automated tests via `test_portfolio_crud_and_cross_user_isolation`.

---

## 3. Financial Integrity & Transactional Concurrency

- **Atomic Transactions**: Portfolio deposits, withdrawals, and trade orders execute within ACID-compliant database transaction boundaries (`db.begin()`).
- **Overdraft Protection**: Any trade or cash withdrawal that would result in a negative cash balance or negative asset quantity is immediately rejected and rolled back before any state persists.
- **Precision Accounting**: All monetary values are strictly typed as `NUMERIC(18, 4)` and quantities as `NUMERIC(18, 8)`.

---

## 4. API Hardening & Secrets Management

- **No Secrets in Browser**: API keys for external market data providers (Alpaca, Binance, Polygon) are strictly maintained on the backend and never exposed to the client bundle or public Next.js environment variables.
- **CORS Allowlist**: Configured with strict origin checks (`ALLOWED_ORIGINS`). Wildcard `*` origins are disabled in production.
- **Structured Error Masking**: Unhandled internal exceptions return clean, standardized error payloads masking internal stack traces:
  ```json
  {
    "error": {
      "code": "INTERNAL_SERVER_ERROR",
      "message": "An unexpected error occurred while processing your request."
    },
    "request_id": "9446d3ea-b586-455b-a8e7-6fa8104ce8e4"
  }
  ```
