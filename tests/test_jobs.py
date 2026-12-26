
import asyncio
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from app.routers import jobs


# ---------- Mock Supabase ----------

class FakeResponse:
    def __init__(self, data):
        self.data = data


class FakePostgrest:
    def auth(self, token):
        pass


class FakeQuery:
    def __init__(self, client):
        self.client = client

    def select(self, *args, **kwargs):
        return self

    def eq(self, *args, **kwargs):
        return self

    def order(self, *args, **kwargs):
        return self

    def update(self, *args, **kwargs):
        return self

    def delete(self):
        return self

    def maybe_single(self):
        return self

    def execute(self):
        if isinstance(self.client.result, Exception):
            raise self.client.result
        return FakeResponse(self.client.result)

class FakeSupabase:
    def __init__(self, result):
        self.result = result
        self.postgrest = FakePostgrest()

    def table(self, name):
        return FakeQuery(self)


@pytest.fixture
def recruiter():
    return SimpleNamespace(id="recruiter-123")


@pytest.fixture
def credentials():
    return HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials="fake-test-token"
    )


@pytest.fixture
def mock_supabase(monkeypatch):
    def set_result(result):
        client = FakeSupabase(result)
        monkeypatch.setattr(
            jobs,
            "create_auth_client",
            lambda: client
        )
        return client

    return set_result


# ---------- Tests ----------

def test_get_all_published_jobs(mock_supabase):
    mock_supabase([
        {"id": 1, "title": "Python Developer", "status": "published"},
        {"id": 2, "title": "Backend Developer", "status": "published"}
    ])

    result = asyncio.run(jobs.get_all_jobs())

    assert result["total"] == 2
    assert len(result["jobs"]) == 2


def test_get_job_by_id(mock_supabase):
    mock_supabase({
        "id": 1,
        "title": "Python Developer",
        "status": "published"
    })

    result = asyncio.run(jobs.get_job(1))

    assert result["id"] == 1
    assert result["status"] == "published"


def test_get_job_not_found(mock_supabase):
    mock_supabase(None)

    with pytest.raises(HTTPException) as exc:
        asyncio.run(jobs.get_job(999))

    assert exc.value.status_code == 404


def test_get_recruiters_own_jobs(
    mock_supabase, recruiter, credentials
):
    mock_supabase([
        {"id": 1, "recruiter_id": "recruiter-123"},
        {"id": 2, "recruiter_id": "recruiter-123"}
    ])

    result = asyncio.run(
        jobs.get_my_jobs(credentials, recruiter)
    )

    assert result["total"] == 2
    assert all(
        job["recruiter_id"] == "recruiter-123"
        for job in result["jobs"]
    )


def test_close_job(
    mock_supabase, recruiter, credentials
):
    mock_supabase([
        {
            "id": 1,
            "recruiter_id": "recruiter-123",
            "status": "closed"
        }
    ])

    result = asyncio.run(
        jobs.close_job(1, credentials, recruiter)
    )

    assert result["message"] == "Job closed successfully"
    assert result["job"]["status"] == "closed"


def test_close_job_not_owned(
    mock_supabase, recruiter, credentials
):
    mock_supabase([])

    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            jobs.close_job(5, credentials, recruiter)
        )

    assert exc.value.status_code == 404


def test_delete_job_with_applications(
    mock_supabase, recruiter, credentials
):
    class ForeignKeyError(Exception):
        code = "23503"

    mock_supabase(ForeignKeyError("Foreign key violation"))

    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            jobs.delete_job(5, credentials, recruiter)
        )

    assert exc.value.status_code == 409
    assert "applications" in exc.value.detail
