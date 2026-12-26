
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status
)
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from supabase import create_client, ClientOptions

from app.config import settings
from app.core.permissions import require_role, require_roles

from app.services.matching_service import match_candidate_to_job
from app.services.ai_service import chat_with_gemini
from app.services.resume_service import analyze_resume


router = APIRouter(
    prefix="/ai",
    tags=["AI Services"]
)

bearer_schema = HTTPBearer()


# ==========================================
# REQUEST SCHEMAS
# ==========================================

class JobMatchRequest(BaseModel):
    candidate_skills: list[str]
    candidate_experience: str
    job_description: str


class ChatRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=4000
    )


# ==========================================
# CANDIDATE-JOB MATCHING
# ==========================================

@router.post("/match")
async def match_candidate(
    request: JobMatchRequest,
    user=Depends(require_role("candidate"))
):
    try:
        result = await run_in_threadpool(
            match_candidate_to_job,
            request.candidate_skills,
            request.candidate_experience,
            request.job_description
        )

        return {
            "success": True,
            "result": result
        }

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

    except Exception as e:
        print("AI MATCHING ERROR:", repr(e))

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Candidate-job matching failed. Please try again later."
        )


# ==========================================
# AI CHATBOT
# ==========================================

@router.post("/chat")
async def chatbot(
    request: ChatRequest,
    user=Depends(require_roles(["candidate", "recruiter"]))
):
    try:
        response = await run_in_threadpool(
            chat_with_gemini,
            request.message
        )

        return {
            "success": True,
            "response": response
        }

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

    except Exception as e:
        print("AI CHATBOT ERROR:", repr(e))

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Chatbot is temporarily unavailable. Please try again later."
        )


# ==========================================
# AI RESUME ANALYSIS
# ==========================================

@router.post("/analyze-resume")
async def analyze_candidate_resume(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_schema),
    user=Depends(require_role("candidate"))
):
    try:
        # Create Supabase client with candidate authentication
        supabase = create_client(
            settings.SUPABASE_URL,
            settings.SUPABASE_KEY,
            options=ClientOptions(
                headers={
                    "Authorization": f"Bearer {credentials.credentials}"
                }
            )
        )

        # Retrieve candidate resume path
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

        resume_path = profile_response.data[0].get("resume_url")

        if not resume_path:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Please upload your resume first"
            )

        # Verify resume belongs to the authenticated candidate
        if not resume_path.startswith(f"{user.id}/"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid resume storage path"
            )

        # Download resume from private Supabase storage
        file_content = await run_in_threadpool(
            supabase.storage
            .from_("resumes")
            .download,
            resume_path
        )

        if not file_content:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Resume file could not be found"
            )

        # Extract filename
        filename = resume_path.split("/")[-1]

        # Analyze resume using Gemini
        result = await run_in_threadpool(
            analyze_resume,
            file_content,
            filename
        )

        return {
            "success": True,
            "message": "Resume analyzed successfully",
            "result": result
        }

    except HTTPException:
        raise

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

    except RuntimeError as e:
        print("RESUME ANALYSIS ERROR:", repr(e))

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Resume analysis service returned an invalid response"
        )

    except Exception as e:
        print("RESUME ANALYSIS ERROR:", repr(e))

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Resume analysis failed. Please try again later."
        )
