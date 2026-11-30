from fastapi import APIRouter, Depends, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.models.job import Job, JobStatus
from app.schemas.common import ApiResponse
from app.schemas.analytics import OptimizationRequest
from app.schemas.job import JobResponse
from app.workers.job_runner import execute_optimization_job

router = APIRouter(tags=["Optimization"])


@router.post("/optimize", response_model=ApiResponse[JobResponse], status_code=status.HTTP_202_ACCEPTED)
async def create_optimization_job(
    payload: OptimizationRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Queue an asynchronous mathematical portfolio optimization job.
    Supports Min-Variance, Max-Sharpe, Target Return, and Risk Parity.
    """
    job = Job(
        user_id=current_user.id,
        type="optimization",
        status=JobStatus.QUEUED,
        progress=0,
        parameters=payload.model_dump(),
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)

    background_tasks.add_task(
        execute_optimization_job,
        job.id,
        current_user.id,
        payload.portfolio_id,
        payload.symbols,
        payload.method,
        payload.target_return,
        payload.min_weight,
        payload.max_weight,
        payload.lookback_days,
    )

    return ApiResponse(
        data=JobResponse(
            job_id=job.id,
            type=job.type,
            status=job.status,
            progress=job.progress,
            result=job.result,
            error_message=job.error_message,
            created_at=job.created_at,
            completed_at=job.completed_at,
        )
    )
