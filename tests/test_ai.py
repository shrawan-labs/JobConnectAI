
import json
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from docx import Document
from fastapi.testclient import TestClient

from app.services import ai_service
from app.services import matching_service
from app.services import resume_service

from app.main import app
from app.core.security import get_user_from_token
from app.core import permissions
from app.routers import ai as ai_router


# ==========================================
# TEST DATA
# ==========================================

VALID_RESUME_ANALYSIS = {
    "overall_score": 82,
    "summary": "A good entry-level technical resume.",
    "skills": {
        "technical": ["Python", "FastAPI", "SQL"],
        "soft": ["Communication", "Teamwork"]
    },
    "experience": ["Academic project experience"],
    "education": ["Computer Science Engineering"],
    "experience_level": "Entry-level",
    "strengths": ["Good technical foundation"],
    "weaknesses": ["Limited professional experience"],
    "recommendations": ["Add more practical projects"],
    "keywords": ["Python", "Backend Development"]
}

VALID_MATCH_RESULT = {
    "match_score": 85,
    "matching_skills": ["Python", "FastAPI"],
    "missing_skills": ["Docker"],
    "experience_match": "Good",
    "recommendations": ["Improve Docker knowledge"],
    "summary": "The candidate is a good match."
}

TEST_USER_ID = "test-user-123"
TEST_TOKEN = "test-token"


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def create_docx_file():
    """Create a sample DOCX resume in memory."""
    document = Document()
    document.add_heading("Sample Resume", level=1)
    document.add_paragraph("Name: Alex Sample")
    document.add_paragraph("Education: Computer Science Engineering")
    document.add_paragraph("Skills: Python, FastAPI, SQL")

    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def create_gemini_response(data):
    """Create a mocked Gemini response."""
    return SimpleNamespace(text=json.dumps(data))


# ==========================================
# RESUME EXTRACTION TESTS
# ==========================================

def test_extract_docx_text():
    file_content = create_docx_file()

    extracted_text = resume_service.extract_docx_text(file_content)

    assert "Alex Sample" in extracted_text
    assert "Computer Science Engineering" in extracted_text
    assert "Python" in extracted_text


def test_extract_resume_text_docx():
    file_content = create_docx_file()

    extracted_text = resume_service.extract_resume_text(
        file_content,
        "resume.docx"
    )

    assert "Sample Resume" in extracted_text
    assert "FastAPI" in extracted_text


def test_extract_resume_rejects_empty_file():
    with pytest.raises(ValueError, match="empty"):
        resume_service.extract_resume_text(b"", "resume.pdf")


def test_extract_resume_rejects_unsupported_format():
    with pytest.raises(ValueError, match="Only PDF and DOCX"):
        resume_service.extract_resume_text(
            b"sample content",
            "resume.txt"
        )


def test_extract_resume_rejects_doc_format():
    with pytest.raises(ValueError, match="Only PDF and DOCX"):
        resume_service.extract_resume_text(
            b"sample content",
            "resume.doc"
        )


def test_extract_invalid_pdf():
    with pytest.raises(ValueError, match="Could not read the PDF"):
        resume_service.extract_resume_text(
            b"This is not a valid PDF",
            "resume.pdf"
        )


def test_extract_invalid_docx():
    with pytest.raises(ValueError, match="Could not read the DOCX"):
        resume_service.extract_resume_text(
            b"This is not a valid DOCX",
            "resume.docx"
        )


def test_extract_pdf_without_readable_text(monkeypatch):
    monkeypatch.setattr(
        resume_service,
        "extract_pdf_text",
        lambda content: ""
    )

    with pytest.raises(ValueError, match="No readable text"):
        resume_service.extract_resume_text(
            b"fake pdf content",
            "resume.pdf"
        )


# ==========================================
# JSON RESPONSE TESTS
# ==========================================

def test_clean_json_response():
    response = """```json
    {"overall_score": 80}
    ```"""

    cleaned = resume_service.clean_json_response(response)

    assert json.loads(cleaned)["overall_score"] == 80


def test_validate_resume_analysis_success():
    result = resume_service.validate_resume_analysis(
        VALID_RESUME_ANALYSIS.copy()
    )

    assert result["overall_score"] == 82
    assert "Python" in result["skills"]["technical"]


def test_validate_resume_analysis_rejects_invalid_score():
    result = VALID_RESUME_ANALYSIS.copy()
    result["overall_score"] = 150

    with pytest.raises(RuntimeError, match="invalid resume score"):
        resume_service.validate_resume_analysis(result)


def test_validate_resume_analysis_rejects_boolean_score():
    result = VALID_RESUME_ANALYSIS.copy()
    result["overall_score"] = True

    with pytest.raises(RuntimeError, match="invalid resume score"):
        resume_service.validate_resume_analysis(result)


def test_validate_resume_analysis_rejects_missing_fields():
    result = VALID_RESUME_ANALYSIS.copy()
    del result["skills"]

    with pytest.raises(RuntimeError, match="incomplete"):
        resume_service.validate_resume_analysis(result)


def test_validate_resume_analysis_rejects_invalid_skills():
    result = VALID_RESUME_ANALYSIS.copy()
    result["skills"] = []

    with pytest.raises(RuntimeError, match="skills"):
        resume_service.validate_resume_analysis(result)


# ==========================================
# AI RESUME ANALYSIS TESTS
# ==========================================

def test_analyze_resume_success(monkeypatch):
    file_content = create_docx_file()

    monkeypatch.setattr(
        resume_service,
        "get_gemini_client",
        lambda: Mock()
    )

    monkeypatch.setattr(
        resume_service,
        "generate_with_retry",
        lambda client, prompt: create_gemini_response(
            VALID_RESUME_ANALYSIS
        )
    )

    result = resume_service.analyze_resume(
        file_content,
        "resume.docx"
    )

    assert result["overall_score"] == 82
    assert result["summary"]
    assert result["skills"]["technical"]
    assert result["recommendations"]


def test_analyze_resume_invalid_json(monkeypatch):
    monkeypatch.setattr(
        resume_service,
        "get_gemini_client",
        lambda: Mock()
    )

    monkeypatch.setattr(
        resume_service,
        "generate_with_retry",
        lambda client, prompt: SimpleNamespace(
            text="Invalid JSON response"
        )
    )

    with pytest.raises(RuntimeError, match="invalid JSON"):
        resume_service.analyze_resume(
            create_docx_file(),
            "resume.docx"
        )


def test_analyze_resume_empty_gemini_response(monkeypatch):
    monkeypatch.setattr(
        resume_service,
        "get_gemini_client",
        lambda: Mock()
    )

    monkeypatch.setattr(
        resume_service,
        "generate_with_retry",
        lambda client, prompt: SimpleNamespace(text="")
    )

    with pytest.raises(RuntimeError, match="empty resume analysis"):
        resume_service.analyze_resume(
            create_docx_file(),
            "resume.docx"
        )


# ==========================================
# CANDIDATE-JOB MATCHING TESTS
# ==========================================

def test_candidate_job_matching_success(monkeypatch):
    monkeypatch.setattr(
        matching_service,
        "get_gemini_client",
        lambda: Mock()
    )

    monkeypatch.setattr(
        matching_service,
        "generate_with_retry",
        lambda client, prompt: create_gemini_response(
            VALID_MATCH_RESULT
        )
    )

    result = matching_service.match_candidate_to_job(
        candidate_skills=["Python", "FastAPI"],
        candidate_experience="1 year",
        job_description="Python backend developer with Docker skills"
    )

    assert result["match_score"] == 85
    assert "Python" in result["matching_skills"]
    assert "Docker" in result["missing_skills"]


def test_candidate_job_matching_rejects_empty_skills():
    with pytest.raises(ValueError, match="skills cannot be empty"):
        matching_service.match_candidate_to_job(
            candidate_skills=[],
            candidate_experience="1 year",
            job_description="Python developer"
        )


def test_candidate_job_matching_rejects_empty_description():
    with pytest.raises(ValueError, match="description cannot be empty"):
        matching_service.match_candidate_to_job(
            candidate_skills=["Python"],
            candidate_experience="1 year",
            job_description=""
        )


def test_candidate_job_matching_rejects_invalid_json(monkeypatch):
    monkeypatch.setattr(
        matching_service,
        "get_gemini_client",
        lambda: Mock()
    )

    monkeypatch.setattr(
        matching_service,
        "generate_with_retry",
        lambda client, prompt: SimpleNamespace(text="Invalid JSON")
    )

    with pytest.raises(RuntimeError, match="invalid JSON"):
        matching_service.match_candidate_to_job(
            candidate_skills=["Python"],
            candidate_experience="1 year",
            job_description="Python backend developer"
        )


# ==========================================
# AI CHATBOT TESTS
# ==========================================

def test_chatbot_success(monkeypatch):
    expected_response = (
        "Prepare Python fundamentals and practice coding."
    )

    monkeypatch.setattr(
        ai_service,
        "get_gemini_client",
        lambda: Mock()
    )

    monkeypatch.setattr(
        ai_service,
        "generate_with_retry",
        lambda client, prompt: SimpleNamespace(
            text=expected_response
        )
    )

    result = ai_service.chat_with_gemini(
        "How do I prepare for a Python interview?"
    )

    assert result == expected_response


def test_chatbot_rejects_empty_message():
    with pytest.raises(ValueError, match="Message cannot be empty"):
        ai_service.chat_with_gemini("")


def test_chatbot_rejects_whitespace_message():
    with pytest.raises(ValueError, match="Message cannot be empty"):
        ai_service.chat_with_gemini("   ")


def test_chatbot_empty_gemini_response(monkeypatch):
    monkeypatch.setattr(
        ai_service,
        "get_gemini_client",
        lambda: Mock()
    )

    monkeypatch.setattr(
        ai_service,
        "generate_with_retry",
        lambda client, prompt: SimpleNamespace(text="")
    )

    with pytest.raises(RuntimeError, match="empty chatbot response"):
        ai_service.chat_with_gemini("Hello")


# ==========================================
# API TEST HELPERS
# ==========================================

class FakeRoleSupabase:
    """Mock Supabase client for role verification."""

    def __init__(self, role):
        self.role = role
        self.postgrest = self

    def auth(self, token):
        return None

    def table(self, table_name):
        return self

    def select(self, *args, **kwargs):
        return self

    def eq(self, *args, **kwargs):
        return self

    def execute(self):
        return SimpleNamespace(data=[{"role": self.role}])


class FakeResumeQuery:
    """Mock Supabase query for resume profile lookup."""

    def __init__(self, resume_path):
        self.resume_path = resume_path

    def select(self, *args, **kwargs):
        return self

    def eq(self, *args, **kwargs):
        return self

    def execute(self):
        return SimpleNamespace(
            data=[{"resume_url": self.resume_path}]
        )


class FakeResumeStorage:
    """Mock Supabase resume storage."""

    def __init__(self, file_content):
        self.file_content = file_content

    def from_(self, bucket_name):
        return self

    def download(self, path):
        return self.file_content


class FakeResumeSupabase:
    """Mock Supabase client for resume analysis."""

    def __init__(self, resume_path, file_content):
        self.resume_path = resume_path
        self.storage = FakeResumeStorage(file_content)

    def table(self, table_name):
        return FakeResumeQuery(self.resume_path)


# ==========================================
# API TEST FIXTURES
# ==========================================

@pytest.fixture
def api_client():
    """Create a test client with mocked authentication."""

    user = SimpleNamespace(
        id=TEST_USER_ID,
        email="test@example.com"
    )

    original_overrides = app.dependency_overrides.copy()

    app.dependency_overrides[get_user_from_token] = lambda: user

    client = TestClient(app)

    yield client

    app.dependency_overrides.clear()
    app.dependency_overrides.update(original_overrides)


@pytest.fixture
def mock_role_lookup(monkeypatch):
    """Mock Supabase role lookup."""

    def set_role(role):
        fake_supabase = FakeRoleSupabase(role)

        monkeypatch.setattr(
            permissions,
            "create_auth_client",
            lambda: fake_supabase
        )

        return fake_supabase

    return set_role


# ==========================================
# JOB MATCHING API TESTS
# ==========================================

def test_ai_match_api_success(
    api_client,
    mock_role_lookup,
    monkeypatch
):
    mock_role_lookup("candidate")

    monkeypatch.setattr(
        ai_router,
        "match_candidate_to_job",
        lambda *args: VALID_MATCH_RESULT
    )

    response = api_client.post(
        "/api/v1/ai/match",
        headers={"Authorization": f"Bearer {TEST_TOKEN}"},
        json={
            "candidate_skills": ["Python", "FastAPI"],
            "candidate_experience": "1 year",
            "job_description": "Python backend developer"
        }
    )

    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["result"]["match_score"] == 85


def test_ai_match_api_rejects_recruiter(
    api_client,
    mock_role_lookup
):
    mock_role_lookup("recruiter")

    response = api_client.post(
        "/api/v1/ai/match",
        headers={"Authorization": f"Bearer {TEST_TOKEN}"},
        json={
            "candidate_skills": ["Python"],
            "candidate_experience": "1 year",
            "job_description": "Python developer"
        }
    )

    assert response.status_code == 403


# ==========================================
# CHATBOT API TESTS
# ==========================================

def test_ai_chat_api_success(
    api_client,
    mock_role_lookup,
    monkeypatch
):
    mock_role_lookup("candidate")

    monkeypatch.setattr(
        ai_router,
        "chat_with_gemini",
        lambda message: "Prepare Python fundamentals."
    )

    response = api_client.post(
        "/api/v1/ai/chat",
        headers={"Authorization": f"Bearer {TEST_TOKEN}"},
        json={"message": "How do I prepare for an interview?"}
    )

    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["response"] == "Prepare Python fundamentals."


def test_ai_chat_api_allows_recruiter(
    api_client,
    mock_role_lookup,
    monkeypatch
):
    mock_role_lookup("recruiter")

    monkeypatch.setattr(
        ai_router,
        "chat_with_gemini",
        lambda message: "Welcome, recruiter."
    )

    response = api_client.post(
        "/api/v1/ai/chat",
        headers={"Authorization": f"Bearer {TEST_TOKEN}"},
        json={"message": "Hello"}
    )

    assert response.status_code == 200
    assert response.json()["success"] is True


def test_ai_chat_api_rejects_empty_message(
    api_client,
    mock_role_lookup
):
    """Test API validation for empty chatbot messages."""

    mock_role_lookup("candidate")

    response = api_client.post(
        "/api/v1/ai/chat",
        headers={"Authorization": f"Bearer {TEST_TOKEN}"},
        json={"message": ""}
    )

    assert response.status_code == 422


# ==========================================
# RESUME ANALYSIS API TESTS
# ==========================================

def test_analyze_resume_api_success(
    api_client,
    mock_role_lookup,
    monkeypatch
):
    mock_role_lookup("candidate")

    resume_path = f"{TEST_USER_ID}/sample.pdf"

    fake_supabase = FakeResumeSupabase(
        resume_path=resume_path,
        file_content=b"sample resume content"
    )

    monkeypatch.setattr(
        ai_router,
        "create_client",
        lambda *args, **kwargs: fake_supabase
    )

    monkeypatch.setattr(
        ai_router,
        "analyze_resume",
        lambda content, filename: VALID_RESUME_ANALYSIS
    )

    response = api_client.post(
        "/api/v1/ai/analyze-resume",
        headers={"Authorization": f"Bearer {TEST_TOKEN}"}
    )

    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["message"] == "Resume analyzed successfully"
    assert response.json()["result"]["overall_score"] == 82


def test_analyze_resume_api_rejects_recruiter(
    api_client,
    mock_role_lookup
):
    mock_role_lookup("recruiter")

    response = api_client.post(
        "/api/v1/ai/analyze-resume",
        headers={"Authorization": f"Bearer {TEST_TOKEN}"}
    )

    assert response.status_code == 403


def test_analyze_resume_api_rejects_missing_resume(
    api_client,
    mock_role_lookup,
    monkeypatch
):
    mock_role_lookup("candidate")

    fake_supabase = FakeResumeSupabase(
        resume_path=None,
        file_content=None
    )

    monkeypatch.setattr(
        ai_router,
        "create_client",
        lambda *args, **kwargs: fake_supabase
    )

    response = api_client.post(
        "/api/v1/ai/analyze-resume",
        headers={"Authorization": f"Bearer {TEST_TOKEN}"}
    )

    assert response.status_code == 404
