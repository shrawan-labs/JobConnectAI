
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.security import get_user_from_token
from app.core.supabase import create_auth_client

bearer_schema = HTTPBearer()


def get_user_role(credentials, user):
    try:
        supabase = create_auth_client()

        # Forward user's JWT to Supabase
        supabase.postgrest.auth(credentials.credentials)

        # Fetch user's role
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

        return profile_response.data[0].get("role")

    except HTTPException:
        raise

    except Exception:
        print("ROLE VERIFICATION ERROR: Database lookup failed")

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to verify user permissions"
        )


def require_role(required_role: str):

    def role_dependency(
        credentials: HTTPAuthorizationCredentials = Depends(bearer_schema),
        user=Depends(get_user_from_token)
    ):
        user_role = get_user_role(credentials, user)

        if user_role != required_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"User does not have the required role: {required_role}"
            )

        return user

    return role_dependency


def require_roles(allowed_roles: list[str]):

    def roles_dependency(
        credentials: HTTPAuthorizationCredentials = Depends(bearer_schema),
        user=Depends(get_user_from_token)
    ):
        user_role = get_user_role(credentials, user)

        if user_role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to use this feature"
            )

        return user

    return roles_dependency
