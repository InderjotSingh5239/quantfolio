from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel
from app.models.job import JobStatus


class JobResponse(BaseModel):
    job_id: str
    type: str
    status: JobStatus
    progress: int
    result: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
