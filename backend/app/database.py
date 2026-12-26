
from supabase import create_client, Client

from app.config import settings


# Initialize Supabase client
supabase: Client = create_client(
    settings.SUPABASE_URL,
    settings.SUPABASE_KEY
)


# Get Supabase client
def get_supabase() -> Client:
    return supabase


# Test database connection
def test_database_connection():
    try:
        (
            supabase
            .table("jobs")
            .select("id")
            .limit(1)
            .execute()
        )

        return {
            "connected": True,
            "message": "Supabase database connected successfully!"
        }

    except Exception as error:
        print("DATABASE CONNECTION ERROR:", repr(error))

        return {
            "connected": False,
            "message": "Database connection failed"
        }