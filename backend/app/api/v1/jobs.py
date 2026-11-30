from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.models.job import Job
from app.schemas.common import ApiResponse
from app.schemas.job import JobResponse

router = APIRouter(prefix="/jobs", tags=["Jobs & Background Tasks"])


@router.get("/{job_id}", response_model=ApiResponse[JobResponse])
async def get_job_status(
    job_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Poll the status and output of an asynchronous background job."""
    res = await db.execute(select(Job).where(and_(Job.id == job_id, Job.user_id == current_user.id)))
    job = res.scalar_one_or_none()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found or access unauthorized.",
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
