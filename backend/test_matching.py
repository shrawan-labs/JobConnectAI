
from app.services.matching_service import match_candidate_to_job


candidate_skills = [
    "Python",
    "FastAPI",
    "PostgreSQL",
    "REST APIs",
    "Git"
]

candidate_experience = "1 year of experience developing backend applications."

job_description = """
We are looking for a Python Backend Developer.

Requirements:
- Strong knowledge of Python
- Experience with FastAPI
- Knowledge of PostgreSQL
- Understanding of REST APIs
- Familiarity with Git
- Knowledge of Docker

Responsibilities:
- Develop backend APIs
- Maintain databases
- Fix bugs and improve performance

Experience: 1-2 years.
"""

try:
    result = match_candidate_to_job(
        candidate_skills=candidate_skills,
        candidate_experience=candidate_experience,
        job_description=job_description
    )

    print("\nCANDIDATE-JOB MATCH RESULT:\n")

    for key, value in result.items():
        print(f"{key}: {value}")

except Exception as e:
    print("FAILED:", type(e).__name__, str(e))
