import pytest
from httpx import AsyncClient
from app.api.deps import get_current_user
from app.main import app
from app.models.portfolio import Portfolio
from decimal import Decimal


@pytest.mark.asyncio
async def test_health_and_ready_endpoints(client: AsyncClient):
    resp = await client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert data["app"] == "Quantfolio"

    ready_resp = await client.get("/ready")
    assert ready_resp.status_code == 200
    assert ready_resp.json()["status"] == "healthy"


@pytest.mark.asyncio
async def test_portfolio_crud_and_cross_user_isolation(
    client: AsyncClient, test_user, other_user, db_session
):
    # Authenticate as test_user
    app.dependency_overrides[get_current_user] = lambda: test_user

    # 1. Create portfolio for test_user
    create_resp = await client.post(
        "/api/v1/portfolios",
        json={"name": "Tech Titans", "base_currency": "USD", "initial_cash": 25000.0},
    )
    assert create_resp.status_code == 201
    p_data = create_resp.json()["data"]
    p_id = p_data["id"]
    assert p_data["name"] == "Tech Titans"

    # 2. test_user can view portfolio
    view_resp = await client.get(f"/api/v1/portfolios/{p_id}")
    assert view_resp.status_code == 200
    assert view_resp.json()["data"]["portfolio"]["id"] == p_id

    # 3. Switch user to other_user -> Cross-user access MUST fail (Section 44)
    app.dependency_overrides[get_current_user] = lambda: other_user
    unauth_resp = await client.get(f"/api/v1/portfolios/{p_id}")
    assert unauth_resp.status_code == 404  # Portfolio not found for this user

    # Cleanup override
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_transaction_api_flow(client: AsyncClient, test_user):
    app.dependency_overrides[get_current_user] = lambda: test_user

    # Create portfolio
    create_resp = await client.post(
        "/api/v1/portfolios",
        json={"name": "Trading Flow", "base_currency": "USD", "initial_cash": 10000.0},
    )
    p_id = create_resp.json()["data"]["id"]

    # Execute BUY transaction via API
    buy_resp = await client.post(
        f"/api/v1/portfolios/{p_id}/transactions",
        json={
            "type": "BUY",
            "quantity": 10.0,
            "price": 150.0,
            "fees": 2.0,
            "symbol": "AAPL",
            "asset_type": "stock",
        },
    )
    assert buy_resp.status_code == 201
    tx_data = buy_resp.json()["data"]
    assert tx_data["symbol"] == "AAPL"
    assert tx_data["quantity"] == 10.0

    # Retrieve holdings
    holdings_resp = await client.get(f"/api/v1/portfolios/{p_id}/holdings")
    assert holdings_resp.status_code == 200
    holdings = holdings_resp.json()["data"]
    assert len(holdings) == 1
    assert holdings[0]["symbol"] == "AAPL"

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_asset_search_and_quote_api(client: AsyncClient, test_user):
    app.dependency_overrides[get_current_user] = lambda: test_user

    # Search assets
    search_resp = await client.get("/api/v1/assets/search?q=AAPL")
    assert search_resp.status_code == 200
    results = search_resp.json()["data"]
    assert any(r["symbol"] == "AAPL" for r in results)

    # Get quote
    quote_resp = await client.get("/api/v1/assets/AAPL/quote")
    assert quote_resp.status_code == 200
    q = quote_resp.json()["data"]
    assert q["symbol"] == "AAPL"
    assert q["price"] > 0.0

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_analytics_and_health_api(client: AsyncClient, test_user):
    app.dependency_overrides[get_current_user] = lambda: test_user

    # Create portfolio with demo seed
    p_resp = await client.post("/api/v1/portfolios/demo/seed")
    assert p_resp.status_code == 200
    p_id = p_resp.json()["data"]["id"]

    # Test performance endpoint
    perf_resp = await client.get(f"/api/v1/portfolios/{p_id}/performance")
    assert perf_resp.status_code == 200
    assert "summary" in perf_resp.json()["data"]

    # Test risk metrics endpoint
    risk_resp = await client.get(f"/api/v1/portfolios/{p_id}/metrics")
    assert risk_resp.status_code == 200
    assert "sharpe_ratio" in risk_resp.json()["data"]["metrics"]

    # Test health score endpoint
    health_resp = await client.get(f"/api/v1/portfolios/{p_id}/health")
    assert health_resp.status_code == 200
    assert "overall_score" in health_resp.json()["data"]

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_optimization_job_api(client: AsyncClient, test_user):
    app.dependency_overrides[get_current_user] = lambda: test_user

    opt_resp = await client.post(
        "/api/v1/optimize",
        json={
            "symbols": ["AAPL", "MSFT", "NVDA", "SPY"],
            "method": "min_variance",
            "min_weight": 0.05,
            "max_weight": 0.50,
        },
    )
    assert opt_resp.status_code == 202
    job_data = opt_resp.json()["data"]
    assert "job_id" in job_data

    app.dependency_overrides.clear()
