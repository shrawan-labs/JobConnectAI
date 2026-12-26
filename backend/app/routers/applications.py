
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.permissions import require_role
from app.core.supabase import create_auth_client
from app.schemas.applications import (
    ApplicationCreateSchema,
    ApplicationStatusUpdateSchema
)
from app.core.security import get_user_from_token

router = APIRouter(
    prefix="/api/v1/applications",
    tags=["Application Management"]
)

bearer_schema = HTTPBearer()


# 1. Apply for a Job (Candidate Only)
@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_application(
    application: ApplicationCreateSchema,
    credentials: HTTPAuthorizationCredentials = Depends(bearer_schema),
    user=Depends(require_role("candidate"))
):
    supabase = create_auth_client()
    supabase.postgrest.auth(credentials.credentials)

    try:
        job_response = (
            supabase.table("jobs")
            .select("id, status")
            .eq("id", application.job_id)
            .eq("status", "published")
            .execute()
        )

        if not job_response.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Published job not found"
            )

        existing_application_response = (
            supabase.table("applications")
            .select("id")
            .eq("job_id", application.job_id)
            .eq("candidate_id", str(user.id))
            .execute()
        )

        if existing_application_response.data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You have already applied for this job"
            )

        profile_response = (
            supabase.table("profiles")
            .select("resume_url")
            .eq("id", str(user.id))
            .execute()
        )

        if not profile_response.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Candidate profile not found"
            )

        resume_url = profile_response.data[0].get("resume_url")

        application_data = {
            "job_id": application.job_id,
            "candidate_id": str(user.id),
            "resume_url": resume_url,
            "cover_letter": application.cover_letter
        }

        response = (
            supabase.table("applications")
            .insert(application_data)
            .execute()
        )

        if not response.data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Application submission failed"
            )

        return {
            "message": "Application submitted successfully",
            "application": response.data[0]
        }

    except HTTPException:
        raise

    except Exception as e:
        print("CREATE APPLICATION ERROR:", repr(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to submit application"
        )


# 2. View My Applications (Candidate Only)
@router.get("/my-applications")
async def get_my_applications(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_schema),
    user=Depends(require_role("candidate"))
):
    supabase = create_auth_client()
    supabase.postgrest.auth(credentials.credentials)

    try:
        response = (
            supabase.table("applications")
            .select("*")
            .eq("candidate_id", str(user.id))
            .order("applied_at", desc=True)
            .execute()
        )

        return {
            "total": len(response.data),
            "applications": response.data
        }

    except Exception as e:
        print("GET MY APPLICATIONS ERROR:", repr(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to fetch applications"
        )


# 3. View Received Applications (Recruiter Only)
@router.get("/received")
async def get_received_applications(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_schema),
    user=Depends(require_role("recruiter"))
):
    supabase = create_auth_client()
    supabase.postgrest.auth(credentials.credentials)

    try:
        jobs_response = (
            supabase.table("jobs")
            .select("id")
            .eq("recruiter_id", str(user.id))
            .execute()
        )

        if not jobs_response.data:
            return {
                "total": 0,
                "applications": []
            }

        job_ids = [job["id"] for job in jobs_response.data]

        applications_response = (
            supabase.table("applications")
            .select("*")
            .in_("job_id", job_ids)
            .order("applied_at", desc=True)
            .execute()
        )

        return {
            "total": len(applications_response.data),
            "applications": applications_response.data
        }

    except Exception as e:
        print("GET RECEIVED APPLICATIONS ERROR:", repr(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to fetch received applications"
        )


# 4. Update Application Status (Recruiter Only)
@router.put("/{application_id}/status")
async def update_application_status(
    application_id: int,
    application: ApplicationStatusUpdateSchema,
    credentials: HTTPAuthorizationCredentials = Depends(bearer_schema),
    user=Depends(require_role("recruiter"))
):
    supabase = create_auth_client()
    supabase.postgrest.auth(credentials.credentials)

    try:
        # Find the application and verify recruiter ownership
        jobs_response = (
            supabase.table("jobs")
            .select("id")
            .eq("recruiter_id", str(user.id))
            .execute()
        )

        if not jobs_response.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No jobs found for this recruiter"
            )

        job_ids = [job["id"] for job in jobs_response.data]

        # Update only an application belonging to recruiter's jobs
        response = (
            supabase.table("applications")
            .update({
                "status": application.status,
                "updated_at": "now()"
            })
            .eq("id", application_id)
            .in_("job_id", job_ids)
            .execute()
        )

        if not response.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Application not found or you do not own this application"
            )

        return {
            "message": "Application status updated successfully",
            "application": response.data[0]
        }

    except HTTPException:
        raise

    except Exception as e:
        print("UPDATE APPLICATION STATUS ERROR:", repr(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to update application status"
        )

# 5. Get Application Details (Candidate and Recruiter)
@router.get("/{application_id}")
async def get_application_details(
    application_id: int,
    credentials: HTTPAuthorizationCredentials = Depends(bearer_schema),
    user=Depends(get_user_from_token)
):
    supabase = create_auth_client()
    supabase.postgrest.auth(credentials.credentials)

    try:
        # Fetch user role from profiles
        profile_response = (
            supabase.table("profiles")
            .select("role")
            .eq("id", str(user.id))
            .execute()
        )

        if not profile_response.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User profile not found"
            )

        user_role = profile_response.data[0].get("role")

        # Allow only candidates and recruiters
        if user_role not in ["candidate", "recruiter"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to view applications"
            )

        # Fetch application
        response = (
            supabase.table("applications")
            .select("*")
            .eq("id", application_id)
            .execute()
        )

        if not response.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Application not found"
            )

        application = response.data[0]

        # Verify candidate ownership
        if user_role == "candidate":
            if str(application["candidate_id"]) != str(user.id):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You are not authorized to view this application"
                )

        # Verify recruiter ownership
        elif user_role == "recruiter":
            job_response = (
                supabase.table("jobs")
                .select("id")
                .eq("id", application["job_id"])
                .eq("recruiter_id", str(user.id))
                .execute()
            )

            if not job_response.data:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You are not authorized to view this application"
                )

        return {
            "message": "Application details fetched successfully",
            "application": application
        }

    except HTTPException:
        raise

    except Exception as e:
        print("GET APPLICATION DETAILS ERROR:", repr(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to fetch application details"
        )
