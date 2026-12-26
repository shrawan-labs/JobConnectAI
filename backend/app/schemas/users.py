
from pydantic import BaseModel
from typing import List, Optional


class CandidateProfileUpdateSchema(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    skills: Optional[List[str]] = None
