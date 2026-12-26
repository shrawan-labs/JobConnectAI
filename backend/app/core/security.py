
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.supabase import create_auth_client


bearer_schema = HTTPBearer(auto_error=False)


async def get_user_from_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_schema)
):
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"}
        )

    token = credentials.credentials

    try:
        auth_client = create_auth_client()
        response = auth_client.auth.get_user(token)

        if response.user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired token",
                headers={"WWW-Authenticate": "Bearer"}
            )

        return response.user

    except HTTPException:
        raise

    except Exception as error:
        error_status = getattr(error, "status", None)

        if (
            type(error).__name__ == "AuthApiError"
            and error_status in (400, 401, 403)
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired token",
                headers={"WWW-Authenticate": "Bearer"}
            )

        print("TOKEN VERIFICATION ERROR:", type(error).__name__)

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to verify authentication"
        )
