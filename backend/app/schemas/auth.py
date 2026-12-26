
from pydantic import BaseModel, Field, EmailStr
from typing import Optional


class CandidateRegisterSchema(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)
    full_name: str
    phone_number: str
    resume_url: Optional[str] = None


class RecruiterRegisterSchema(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)
    company_name: str
    phone_number: str


class CandidateLoginSchema(BaseModel):
    email: EmailStr
    password: str


class RecruiterLoginSchema(BaseModel):
    email: EmailStr
    password: str


class CandidateUpdateSchema(BaseModel):
    full_name: Optional[str] = None
    phone_number: Optional[str] = None
    resume_url: Optional[str] = None

class RefreshTokenSchema(BaseModel):
    refresh_token: str = Field(..., min_length=1)