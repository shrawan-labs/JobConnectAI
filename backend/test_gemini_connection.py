from app.services.ai_service import test_gemini_connection


if __name__ == "__main__":
    try:
        result = test_gemini_connection()
        print("SUCCESS:", result)

    except Exception as e:
        print("FAILED:", type(e).__name__, str(e))