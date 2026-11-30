from fastapi import APIRouter
from app.api.v1.auth import router as auth_router
from app.api.v1.portfolios import router as portfolios_router
from app.api.v1.transactions import router as transactions_router
from app.api.v1.assets import router as assets_router
from app.api.v1.analytics import router as analytics_router
from app.api.v1.optimization import router as optimization_router
from app.api.v1.simulation import router as simulation_router
from app.api.v1.jobs import router as jobs_router
from app.api.v1.alerts import router as alerts_router

api_v1_router = APIRouter()

api_v1_router.include_router(auth_router)
api_v1_router.include_router(portfolios_router)
api_v1_router.include_router(transactions_router)
api_v1_router.include_router(assets_router)
api_v1_router.include_router(analytics_router)
api_v1_router.include_router(optimization_router)
api_v1_router.include_router(simulation_router)
api_v1_router.include_router(jobs_router)
api_v1_router.include_router(alerts_router)
