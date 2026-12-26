
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.supabase import create_auth_client


bearer_schema = HTTPBearer()


async def get_user_from_token(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_schema)
):
    token = credentials.credentials

    auth_client = create_auth_client()

    try:
        response = auth_client.auth.get_user(token)

        if response.user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired token"
            )

        return response.user

    except HTTPException:
        raise

    except Exception as e:
        print("TOKEN VERIFICATION ERROR:", repr(e))

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token"
        )
