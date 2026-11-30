from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.models.alert import Alert
from app.schemas.common import ApiResponse
from app.schemas.alert import AlertCreate, AlertUpdate, AlertResponse
from app.services.portfolio_service import portfolio_service

router = APIRouter(tags=["Alerts & Guardrails"])


@router.post("/portfolios/{portfolio_id}/alerts", response_model=ApiResponse[AlertResponse], status_code=status.HTTP_201_CREATED)
async def create_alert(
    portfolio_id: str,
    payload: AlertCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a portfolio risk guardrail alert (Drawdown or Volatility threshold)."""
    await portfolio_service.get_portfolio_by_id(db, current_user.id, portfolio_id)

    alert = Alert(
        user_id=current_user.id,
        portfolio_id=portfolio_id,
        type=payload.type,
        threshold=payload.threshold,
        enabled=payload.enabled,
    )
    db.add(alert)
    await db.commit()
    await db.refresh(alert)

    return ApiResponse(
        data=AlertResponse(
            id=alert.id,
            portfolio_id=alert.portfolio_id,
            type=alert.type,
            threshold=float(alert.threshold),
            enabled=alert.enabled,
            last_triggered_at=alert.last_triggered_at,
            created_at=alert.created_at,
        )
    )


@router.get("/portfolios/{portfolio_id}/alerts", response_model=ApiResponse[List[AlertResponse]])
async def list_alerts(
    portfolio_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List risk alerts configured for a portfolio."""
    await portfolio_service.get_portfolio_by_id(db, current_user.id, portfolio_id)

    res = await db.execute(
        select(Alert).where(and_(Alert.portfolio_id == portfolio_id, Alert.user_id == current_user.id))
    )
    alerts = res.scalars().all()

    return ApiResponse(
        data=[
            AlertResponse(
                id=a.id,
                portfolio_id=a.portfolio_id,
                type=a.type,
                threshold=float(a.threshold),
                enabled=a.enabled,
                last_triggered_at=a.last_triggered_at,
                created_at=a.created_at,
            )
            for a in alerts
        ]
    )


@router.patch("/alerts/{alert_id}", response_model=ApiResponse[AlertResponse])
async def update_alert(
    alert_id: str,
    payload: AlertUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update or toggle an alert."""
    res = await db.execute(select(Alert).where(and_(Alert.id == alert_id, Alert.user_id == current_user.id)))
    alert = res.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found.")

    if payload.threshold is not None:
        alert.threshold = payload.threshold
    if payload.enabled is not None:
        alert.enabled = payload.enabled

    await db.commit()
    await db.refresh(alert)

    return ApiResponse(
        data=AlertResponse(
            id=alert.id,
            portfolio_id=alert.portfolio_id,
            type=alert.type,
            threshold=float(alert.threshold),
            enabled=alert.enabled,
            last_triggered_at=alert.last_triggered_at,
            created_at=alert.created_at,
        )
    )


@router.delete("/alerts/{alert_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_alert(
    alert_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete an alert."""
    res = await db.execute(select(Alert).where(and_(Alert.id == alert_id, Alert.user_id == current_user.id)))
    alert = res.scalar_one_or_none()
    if alert:
        await db.delete(alert)
        await db.commit()
    return None
