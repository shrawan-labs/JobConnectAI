
import os
import zipfile
from io import BytesIO
from uuid import uuid4

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
    UploadFile,
    File
)
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from supabase import create_client, ClientOptions

from app.core.security import get_user_from_token
from app.core.supabase import create_auth_client
from app.core.permissions import require_role
from app.schemas.users import CandidateProfileUpdateSchema
from app.config import settings


router = APIRouter(
    prefix="/api/v1/users",
    tags=["users"]
)

bearer_schema = HTTPBearer()

MAX_FILE_SIZE = 7 * 1024 * 1024

ALLOWED_FILES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
}


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def validate_resume_file(file_content: bytes, extension: str):
    """Validate the actual file format using its contents."""

    if extension == ".pdf":
        if not file_content.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid PDF file"
            )

    elif extension == ".docx":
        try:
            with zipfile.ZipFile(BytesIO(file_content)) as archive:
                files = set(archive.namelist())

                if (
                    "[Content_Types].xml" not in files
                    or "word/document.xml" not in files
                ):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Invalid DOCX file"
                    )

        except zipfile.BadZipFile:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid DOCX file"
            )

        except OSError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not validate DOCX file"
            )


def get_user_storage_client(token: str):
    """Create a Supabase client using the authenticated user's token."""

    return create_client(
        settings.SUPABASE_URL,
        settings.SUPABASE_KEY,
        options=ClientOptions(
            headers={
                "Authorization": f"Bearer {token}"
            }
        )
    )


# ==========================================
# VIEW CURRENT USER PROFILE
# ==========================================

@router.get("/me")
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_schema),
    user=Depends(get_user_from_token)
):
    supabase = create_auth_client()
    supabase.postgrest.auth(credentials.credentials)

    profile_response = (
        supabase.table("profiles")
        .select("full_name, phone, role, skills, resume_url")
        .eq("id", str(user.id))
        .execute()
    )

    if not profile_response.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User profile not found"
        )

    profile = profile_response.data[0]

    return {
        "user_id": str(user.id),
        "email": user.email,
        "full_name": profile.get("full_name"),
        "phone_number": profile.get("phone"),
        "role": profile.get("role"),
        "skills": profile.get("skills") or [],
        "resume_url": profile.get("resume_url")
    }


# ==========================================
# UPDATE CANDIDATE PROFILE
# ==========================================

@router.put("/me")
async def update_candidate_profile(
    profile_data: CandidateProfileUpdateSchema,
    credentials: HTTPAuthorizationCredentials = Depends(bearer_schema),
    user=Depends(require_role("candidate"))
):
    supabase = create_auth_client()
    supabase.postgrest.auth(credentials.credentials)

    updated_data = profile_data.model_dump(exclude_unset=True)

    if not updated_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No profile information provided"
        )

    response = (
        supabase.table("profiles")
        .update(updated_data)
        .eq("id", str(user.id))
        .execute()
    )

    if not response.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile update failed"
        )

    return {
        "message": "Candidate profile updated successfully",
        "profile": response.data[0]
    }


# ==========================================
# UPLOAD CANDIDATE RESUME
# ==========================================

@router.post("/upload-resume")
async def upload_candidate_resume(
    file: UploadFile = File(...),
    credentials: HTTPAuthorizationCredentials = Depends(bearer_schema),
    user=Depends(require_role("candidate"))
):
    uploaded_path = None
    supabase = None

    try:
        # Validate filename
        original_filename = (file.filename or "").replace("\\", "/")
        filename = original_filename.rsplit("/", 1)[-1].strip()

        if not filename or "\x00" in filename:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid filename"
            )

        extension = os.path.splitext(filename)[1].lower()

        if extension not in ALLOWED_FILES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only PDF and DOCX files are allowed"
            )

        expected_content_type = ALLOWED_FILES[extension]

        # Validate MIME type when provided
        if file.content_type and file.content_type != expected_content_type:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid file type"
            )

        # Read only the maximum permitted size plus one byte
        file_content = await file.read(MAX_FILE_SIZE + 1)

        if not file_content:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file is empty"
            )

        if len(file_content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_LARGE,
                detail="Resume file must not exceed 7 MB"
            )

        # Validate actual file contents
        validate_resume_file(file_content, extension)

        # Generate a unique storage path
        user_id = str(user.id)
        unique_filename = f"{uuid4()}{extension}"
        storage_path = f"{user_id}/{unique_filename}"

        # Use the authenticated user's Supabase token
        supabase = get_user_storage_client(
            credentials.credentials
        )

        # Upload resume
        supabase.storage.from_("resumes").upload(
            path=storage_path,
            file=file_content,
            file_options={
                "content-type": expected_content_type,
                "upsert": "false"
            }
        )

        uploaded_path = storage_path

        # Update candidate profile
        profile_response = (
            supabase.table("profiles")
            .update({"resume_url": storage_path})
            .eq("id", user_id)
            .execute()
        )

        if not profile_response.data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not save resume path in profile"
            )

        return {
            "message": "Resume uploaded successfully",
            "filename": filename,
            "storage_path": storage_path,
            "resume_url": storage_path
        }

    except HTTPException:
        if uploaded_path and supabase:
            try:
                supabase.storage.from_("resumes").remove(
                    [uploaded_path]
                )
            except Exception as cleanup_error:
                print("RESUME CLEANUP ERROR:", repr(cleanup_error))

        raise

    except Exception as e:
        if uploaded_path and supabase:
            try:
                supabase.storage.from_("resumes").remove(
                    [uploaded_path]
                )
            except Exception as cleanup_error:
                print("RESUME CLEANUP ERROR:", repr(cleanup_error))

        print("RESUME UPLOAD ERROR:", repr(e))

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Resume upload failed"
        )

    finally:
        await file.close()


# ==========================================
# GENERATE SIGNED URL FOR CANDIDATE RESUME
# ==========================================

@router.get("/resume")
async def get_candidate_resume(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_schema),
    user=Depends(require_role("candidate"))
):
    try:
        supabase = get_user_storage_client(
            credentials.credentials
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

        resume_path = profile_response.data[0].get("resume_url")

        if not resume_path:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No resume uploaded"
            )

        # Ensure the candidate can access only their own storage folder
        if (
            not isinstance(resume_path, str)
            or not resume_path.startswith(f"{user.id}/")
            or ".." in resume_path.split("/")
            or len(resume_path.split("/")) != 2
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid resume storage path"
            )

        signed_url_response = (
            supabase.storage
            .from_("resumes")
            .create_signed_url(
                path=resume_path,
                expires_in=300
            )
        )

        signed_url = (
            signed_url_response.get("signedURL")
            or signed_url_response.get("signedUrl")
        )

        if not signed_url:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Could not generate signed URL"
            )

        return {
            "message": "Resume URL generated successfully",
            "signed_url": signed_url,
            "expires_in": 300
        }

    except HTTPException:
        raise

    except Exception as e:
        print("SIGNED URL ERROR:", repr(e))

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not generate resume URL"
        )


# ==========================================
# RECRUITER DASHBOARD
# ==========================================

@router.get("/recruiter/dashboard")
async def recruiter_dashboard(
    user=Depends(require_role("recruiter"))
):
    return {
        "message": "Welcome to the Recruiter Dashboard",
        "user_id": str(user.id),
        "email": user.email,
        "role": "recruiter"
    }
