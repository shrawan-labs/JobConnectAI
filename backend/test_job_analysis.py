
from app.services.ai_service import analyze_job_description


sample_job = """
We are looking for a Python Backend Developer.

Requirements:
- Strong knowledge of Python
- Experience with FastAPI
- Knowledge of PostgreSQL
- Understanding of REST APIs
- Familiarity with Git

Responsibilities:
- Develop backend APIs
- Maintain databases
- Fix bugs and improve performance

Experience: 1-2 years.
"""

try:
    result = analyze_job_description(sample_job)

    print("\nJOB ANALYSIS RESULT:\n")
    print(result)

except Exception as e:
    print("FAILED:", type(e).__name__, str(e))
