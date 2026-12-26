
from fastapi import APIRouter, HTTPException, status

from app.core.supabase import create_auth_client

from app.schemas.auth import (
    CandidateRegisterSchema,
    CandidateLoginSchema,
    RecruiterRegisterSchema,
    RecruiterLoginSchema,
    RefreshTokenSchema
)


router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Authentication"]
)


# Candidate Registration
@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register_candidate(candidate: CandidateRegisterSchema):

    supabase = create_auth_client()

    try:
        auth_response = supabase.auth.sign_up({
            "email": candidate.email,
            "password": candidate.password,
            "options": {
                "data": {
                    "full_name": candidate.full_name
                }
            }
        })

        user = auth_response.user

        if user is None:
            raise HTTPException(
                status_code=400,
                detail="Candidate registration failed"
            )

        profile_data = {
            "id": str(user.id),
            "email": candidate.email,
            "full_name": candidate.full_name,
            "phone": candidate.phone_number,
            "resume_url": candidate.resume_url,
            "role": "candidate"
        }

        supabase.table("profiles").insert(profile_data).execute()

        return {
            "message": "Candidate registered successfully",
            "user_id": str(user.id),
            "email": candidate.email,
            "full_name": candidate.full_name,
            "role": "candidate"
        }

    except HTTPException:
        raise

    except Exception as e:
        print("CANDIDATE REGISTRATION ERROR:", repr(e))
        raise HTTPException(
            status_code=400,
            detail="Candidate registration failed"
        )


# Recruiter Registration
@router.post("/register/recruiter", status_code=status.HTTP_201_CREATED)
async def register_recruiter(recruiter: RecruiterRegisterSchema):

    supabase = create_auth_client()

    try:
        auth_response = supabase.auth.sign_up({
            "email": recruiter.email,
            "password": recruiter.password,
            "options": {
                "data": {
                    "company_name": recruiter.company_name
                }
            }
        })

        user = auth_response.user

        if user is None:
            raise HTTPException(
                status_code=400,
                detail="Recruiter registration failed"
            )

        profile_data = {
            "id": str(user.id),
            "email": recruiter.email,
            "full_name": recruiter.company_name,
            "company_name": recruiter.company_name,
            "phone": recruiter.phone_number,
            "role": "recruiter"
        }

        supabase.table("profiles").insert(profile_data).execute()

        return {
            "message": "Recruiter registered successfully",
            "user_id": str(user.id),
            "email": recruiter.email,
            "company_name": recruiter.company_name,
            "role": "recruiter"
        }

    except HTTPException:
        raise

    except Exception as e:
        print("RECRUITER REGISTRATION ERROR:", repr(e))
        raise HTTPException(
            status_code=400,
            detail="Recruiter registration failed"
        )


# Candidate Login
@router.post("/login")
async def login_candidate(candidate: CandidateLoginSchema):

    supabase = create_auth_client()

    try:
        auth_response = supabase.auth.sign_in_with_password({
            "email": candidate.email,
            "password": candidate.password
        })

        user = auth_response.user
        session = auth_response.session

        if user is None or session is None:
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )

        profile_response = (
            supabase.table("profiles")
            .select("role")
            .eq("id", str(user.id))
            .limit(1)
            .execute()
        )

        if not profile_response.data:
            raise HTTPException(
                status_code=403,
                detail="User profile not found"
            )

        role = profile_response.data[0]["role"]

        if role != "candidate":
            raise HTTPException(
                status_code=403,
                detail="Candidate access only"
            )

        return {
            "message": "Candidate login successful",
            "user": {
                "id": str(user.id),
                "email": user.email,
                "role": role
            },
            "access_token": session.access_token,
            "refresh_token": session.refresh_token,
            "token_type": "bearer"
        }

    except HTTPException:
        raise

    except Exception as e:
        print("CANDIDATE LOGIN ERROR:", repr(e))
        raise HTTPException(
            status_code=401,
            detail="Candidate login failed"
        )


# Recruiter Login
@router.post("/login/recruiter")
async def login_recruiter(recruiter: RecruiterLoginSchema):

    supabase = create_auth_client()

    try:
        auth_response = supabase.auth.sign_in_with_password({
            "email": recruiter.email,
            "password": recruiter.password
        })

        user = auth_response.user
        session = auth_response.session

        if user is None or session is None:
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )

        profile_response = (
            supabase.table("profiles")
            .select("role")
            .eq("id", str(user.id))
            .limit(1)
            .execute()
        )

        if not profile_response.data:
            raise HTTPException(
                status_code=403,
                detail="User profile not found"
            )

        role = profile_response.data[0]["role"]

        if role != "recruiter":
            raise HTTPException(
                status_code=403,
                detail="Recruiter access only"
            )

        return {
            "message": "Recruiter login successful",
            "user": {
                "id": str(user.id),
                "email": user.email,
                "role": role
            },
            "access_token": session.access_token,
            "refresh_token": session.refresh_token,
            "token_type": "bearer"
        }

    except HTTPException:
        raise

    except Exception as e:
        print("RECRUITER LOGIN ERROR:", repr(e))
        raise HTTPException(
            status_code=401,
            detail="Recruiter login failed"
        )

# Refresh Access Token
@router.post("/refresh")
async def refresh_access_token(data: RefreshTokenSchema):

    supabase = create_auth_client()

    try:
        auth_response = supabase.auth.refresh_session(
            data.refresh_token
        )

        user = auth_response.user
        session = auth_response.session

        if user is None or session is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token"
            )

        return {
            "message": "Token refreshed successfully",
            "user": {
                "id": str(user.id),
                "email": user.email
            },
            "access_token": session.access_token,
            "refresh_token": session.refresh_token,
            "token_type": "bearer"
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token"
        )