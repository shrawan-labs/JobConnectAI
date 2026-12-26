
from supabase import create_client, Client
from app.config import settings


def create_auth_client() -> Client:
    return create_client(
        settings.SUPABASE_URL,
        settings.SUPABASE_KEY
    )
