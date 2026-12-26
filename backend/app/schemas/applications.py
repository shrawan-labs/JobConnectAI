
from pydantic import BaseModel, Field
from typing import Optional, Literal


class ApplicationCreateSchema(BaseModel):
    job_id: int = Field(..., gt=0)
    cover_letter: Optional[str] = Field(None, min_length=20)


class ApplicationStatusUpdateSchema(BaseModel):
    status: Literal[
        "pending",
        "reviewing",
        "shortlisted",
        "rejected",
        "accepted"
    ]
