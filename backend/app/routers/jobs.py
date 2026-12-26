
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.supabase import create_auth_client
from app.core.permissions import require_role
from app.schemas.jobs import JobCreateSchema, JobUpdateSchema


router = APIRouter(
    prefix="/api/v1/jobs",
    tags=["Job Management"]
)

bearer_schema = HTTPBearer()


# 1. Create Job (Recruiter Only)
@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_job(
    job: JobCreateSchema,
    credentials: HTTPAuthorizationCredentials = Depends(bearer_schema),
    user=Depends(require_role("recruiter"))
):
    supabase = create_auth_client()
    supabase.postgrest.auth(credentials.credentials)

    try:
        profile_response = (
            supabase.table("profiles")
            .select("company_name, full_name")
            .eq("id", str(user.id))
            .single()
            .execute()
        )

        profile = profile_response.data
        company_name = profile.get("company_name") or profile.get("full_name")

        if not company_name:
            raise HTTPException(
                status_code=400,
                detail="Recruiter company name not found"
            )

        job_data = {
            "recruiter_id": str(user.id),
            "company_name": company_name,
            **job.model_dump()
        }

        response = (
            supabase.table("jobs")
            .insert(job_data)
            .execute()
        )

        return {
            "message": "Job created successfully",
            "job": response.data[0]
        }

    except HTTPException:
        raise

    except Exception as e:
        print("CREATE JOB ERROR:", repr(e))
        raise HTTPException(
            status_code=400,
            detail="Job creation failed"
        )


# 2. Get Recruiter's Jobs
@router.get("/my-jobs")
async def get_my_jobs(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_schema),
    user=Depends(require_role("recruiter"))
):
    supabase = create_auth_client()
    supabase.postgrest.auth(credentials.credentials)

    try:
        response = (
            supabase.table("jobs")
            .select("*")
            .eq("recruiter_id", str(user.id))
            .order("created_at", desc=True)
            .execute()
        )

        return {
            "total": len(response.data),
            "jobs": response.data
        }

    except Exception as e:
        print("GET MY JOBS ERROR:", repr(e))
        raise HTTPException(
            status_code=400,
            detail="Unable to fetch recruiter jobs"
        )


# 3. Get All Published Jobs (Public)
@router.get("/")
async def get_all_jobs():

    supabase = create_auth_client()

    try:
        response = (
            supabase.table("jobs")
            .select("*")
            .eq("status", "published")
            .order("created_at", desc=True)
            .execute()
        )

        return {
            "total": len(response.data),
            "jobs": response.data
        }

    except Exception as e:
        print("GET ALL JOBS ERROR:", repr(e))
        raise HTTPException(
            status_code=400,
            detail="Unable to fetch jobs"
        )


# 4. Get Job By ID (Public)
@router.get("/{job_id}")
async def get_job(job_id: int):

    supabase = create_auth_client()

    try:
        response = (
            supabase.table("jobs")
            .select("*")
            .eq("id", job_id)
            .eq("status", "published")
            .maybe_single()
            .execute()
        )

        if not response or not response.data:
            raise HTTPException(
                status_code=404,
                detail="Published job not found"
            )

        return response.data

    except HTTPException:
        raise

    except Exception as e:
        print("GET JOB ERROR:", repr(e))
        raise HTTPException(
            status_code=400,
            detail="Unable to fetch job"
        )


# 5. Update Job (Recruiter Only)
@router.put("/{job_id}")
async def update_job(
    job_id: int,
    job: JobUpdateSchema,
    credentials: HTTPAuthorizationCredentials = Depends(bearer_schema),
    user=Depends(require_role("recruiter"))
):
    supabase = create_auth_client()
    supabase.postgrest.auth(credentials.credentials)

    try:
        update_data = job.model_dump(exclude_unset=True)

        if not update_data:
            raise HTTPException(
                status_code=400,
                detail="No update data provided"
            )

        if (
            update_data.get("status") is not None
            and update_data["status"] not in ["draft", "published", "closed"]
        ):
            raise HTTPException(
                status_code=400,
                detail="Invalid job status"
            )

        response = (
            supabase.table("jobs")
            .update(update_data)
            .eq("id", job_id)
            .eq("recruiter_id", str(user.id))
            .execute()
        )

        if not response.data:
            raise HTTPException(
                status_code=404,
                detail="Job not found or you do not own this job"
            )

        return {
            "message": "Job updated successfully",
            "job": response.data[0]
        }

    except HTTPException:
        raise

    except Exception as e:
        print("UPDATE JOB ERROR:", repr(e))
        raise HTTPException(
            status_code=400,
            detail="Job update failed"
        )


# 6. Close Job (Recruiter Only)
@router.patch("/{job_id}/close")
async def close_job(
    job_id: int,
    credentials: HTTPAuthorizationCredentials = Depends(bearer_schema),
    user=Depends(require_role("recruiter"))
):
    supabase = create_auth_client()
    supabase.postgrest.auth(credentials.credentials)

    try:
        response = (
            supabase.table("jobs")
            .update({"status": "closed"})
            .eq("id", job_id)
            .eq("recruiter_id", str(user.id))
            .execute()
        )

        if not response.data:
            raise HTTPException(
                status_code=404,
                detail="Job not found or you do not own this job"
            )

        return {
            "message": "Job closed successfully",
            "job": response.data[0]
        }

    except HTTPException:
        raise

    except Exception as e:
        print("CLOSE JOB ERROR:", repr(e))
        raise HTTPException(
            status_code=500,
            detail="Failed to close job"
        )


# 7. Delete Job (Recruiter Only)
@router.delete("/{job_id}")
async def delete_job(
    job_id: int,
    credentials: HTTPAuthorizationCredentials = Depends(bearer_schema),
    user=Depends(require_role("recruiter"))
):
    supabase = create_auth_client()
    supabase.postgrest.auth(credentials.credentials)

    try:
        response = (
            supabase.table("jobs")
            .delete()
            .eq("id", job_id)
            .eq("recruiter_id", str(user.id))
            .execute()
        )

        if not response.data:
            raise HTTPException(
                status_code=404,
                detail="Job not found or you do not own this job"
            )

        return {
            "message": "Job deleted successfully"
        }

    except HTTPException:
        raise

    except Exception as e:
        error_message = str(e)
        error_code = getattr(e, "code", None)

        print("DELETE JOB ERROR:", repr(e))

        # PostgreSQL error 23503 = Foreign key violation
        if error_code == "23503" or "23503" in error_message:
            raise HTTPException(
                status_code=409,
                detail=(
                    "Cannot delete this job because applications "
                    "are associated with it."
                )
            )

        raise HTTPException(
            status_code=500,
            detail="Job deletion failed"
        )
