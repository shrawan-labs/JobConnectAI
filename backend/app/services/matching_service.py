
import json

from app.services.ai_service import get_gemini_client, generate_with_retry
from app.config import settings


def match_candidate_to_job(
    candidate_skills: list[str],
    candidate_experience: str,
    job_description: str
):
    """Compare a candidate's qualifications with a job description."""

    if not candidate_skills:
        raise ValueError("Candidate skills cannot be empty")

    if not job_description or not job_description.strip():
        raise ValueError("Job description cannot be empty")

    client = get_gemini_client()

    prompt = f"""
    You are an AI recruitment assistant for JobConnectAI.

    Compare the candidate's qualifications with the job description.

    CANDIDATE SKILLS:
    {", ".join(candidate_skills)}

    CANDIDATE EXPERIENCE:
    {candidate_experience}

    JOB DESCRIPTION:
    {job_description}

    Evaluate the candidate fairly.

    Return ONLY valid JSON in this exact structure:

    {{
        "match_score": 75,
        "matching_skills": ["Python", "FastAPI"],
        "missing_skills": ["Docker"],
        "experience_match": "Good",
        "recommendations": [
            "Improve knowledge of Docker"
        ],
        "summary": "The candidate is a good match."
    }}

    Rules:
    - match_score must be an integer between 0 and 100.
    - Do not invent candidate qualifications.
    - Only identify missing skills that are relevant to the job.
    - Consider experience requirements.
    - Keep recommendations practical.
    """

    response = generate_with_retry(client, prompt)

    if not response.text:
        raise RuntimeError("Gemini returned an empty matching result")

    try:
        result = json.loads(response.text.strip())

        score = result.get("match_score")

        if isinstance(score, bool) or not isinstance(score, int) or not 0 <= score <= 100:
            raise ValueError("Invalid match score returned by Gemini")

        required_fields = [
            "matching_skills",
            "missing_skills",
            "experience_match",
            "recommendations",
            "summary"
        ]

        if not all(field in result for field in required_fields):
            raise ValueError("Gemini returned an incomplete matching result")

        return result

    except json.JSONDecodeError as e:
        raise RuntimeError("Gemini returned invalid JSON") from e
