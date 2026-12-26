
import time

from google import genai
from google.genai import errors

from app.config import settings


def get_gemini_client():
    """Create and return a Gemini API client."""

    if not settings.GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is not configured")

    return genai.Client(api_key=settings.GEMINI_API_KEY)


def generate_with_retry(client, prompt):
    """Retry Gemini requests when the service returns HTTP 503."""

    max_attempts = 3

    for attempt in range(max_attempts):
        try:
            return client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=prompt
            )

        except errors.ServerError as e:
            if getattr(e, "code", None) != 503:
                raise

            if attempt == max_attempts - 1:
                raise

            wait_time = 2 ** (attempt + 1)

            print(
                f"Gemini temporarily unavailable. "
                f"Retrying in {wait_time} seconds..."
            )

            time.sleep(wait_time)


def test_gemini_connection():
    """Test the Gemini API connection."""

    client = get_gemini_client()

    response = generate_with_retry(
        client,
        "Reply with exactly: JobConnectAI Gemini connection successful."
    )

    if not response.text:
        raise RuntimeError("Gemini returned an empty response")

    return response.text.strip()


def analyze_job_description(job_description: str):
    """Analyze a job description using Gemini."""

    if not job_description or not job_description.strip():
        raise ValueError("Job description cannot be empty")

    client = get_gemini_client()

    prompt = f"""
    Analyze the following job description for a job portal.

    Identify:
    1. Required technical and soft skills
    2. Preferred skills
    3. Expected experience level
    4. Main job responsibilities
    5. Important keywords

    Do not invent requirements that are not supported
    by the job description.

    Job Description:
    {job_description}
    """

    response = generate_with_retry(client, prompt)

    if not response.text:
        raise RuntimeError("Gemini returned an empty analysis")

    return response.text.strip()


def chat_with_gemini(message: str, conversation_history: list = None):
    """Generate a JobConnectAI chatbot response using Gemini."""

    if not message or not message.strip():
        raise ValueError("Message cannot be empty")

    client = get_gemini_client()

    system_prompt = """
    You are JobConnectAI, an intelligent career and recruitment assistant.

    Your responsibilities:
    1. Answer questions about job searching.
    2. Provide career guidance.
    3. Help users improve their resumes.
    4. Explain job requirements and skills.
    5. Give interview preparation advice.
    6. Help candidates understand job matching.
    7. Assist recruiters with recruitment-related questions.

    Keep answers clear, helpful, professional and practical.

    Do not invent job vacancies, company information,
    or candidate qualifications.

    If a question is unrelated to careers, jobs,
    recruitment or professional development,
    politely guide the user back to these topics.
    """

    history_text = ""

    if conversation_history:
        for item in conversation_history[-10:]:
            role = item.get("role")
            content = item.get("content")

            if role in ("user", "assistant") and isinstance(content, str):
                history_text += f"\n{role.upper()}: {content}"

    prompt = f"""
    {system_prompt}

    Previous conversation:
    {history_text}

    USER: {message}

    ASSISTANT:
    """

    response = generate_with_retry(client, prompt)

    if not response.text:
        raise RuntimeError("Gemini returned an empty chatbot response")

    return response.text.strip()
