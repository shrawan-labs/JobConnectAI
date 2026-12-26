
import asyncio
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from app.routers import applications


# ---------- Mock Supabase ----------

class FakeResponse:
    def __init__(self, data):
        self.data = data


class FakePostgrest:
    def auth(self, token):
        pass


class FakeQuery:
    def __init__(self, client, table):
        self.client = client
        self.table = table

    def select(self, *args, **kwargs):
        return self

    def eq(self, *args, **kwargs):
        return self

    def order(self, *args, **kwargs):
        return self

    def in_(self, *args, **kwargs):
        return self

    def update(self, *args, **kwargs):
        return self

    def insert(self, *args, **kwargs):
        return self

    def execute(self):
        results = self.client.results[self.table]
        result = results.pop(0)

        if isinstance(result, Exception):
            raise result

        return FakeResponse(result)


class FakeSupabase:
    def __init__(self, results):
        self.results = {
            table: list(values)
            for table, values in results.items()
        }
        self.postgrest = FakePostgrest()

    def table(self, name):
        return FakeQuery(self, name)


@pytest.fixture
def recruiter():
    return SimpleNamespace(id="recruiter-123")


@pytest.fixture
def candidate():
    return SimpleNamespace(id="candidate-123")


@pytest.fixture
def credentials():
    return HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials="fake-test-token"
    )


@pytest.fixture
def mock_supabase(monkeypatch):
    def set_results(results):
        client = FakeSupabase(results)
        monkeypatch.setattr(
            applications,
            "create_auth_client",
            lambda: client
        )
        return client

    return set_results


# ---------- Candidate Application Tests ----------

def test_create_application_success(
    mock_supabase, candidate, credentials
):
    mock_supabase({
        "jobs": [[{"id": 11, "status": "published"}]],
        "applications": [
            [],
            [{
                "id": 1,
                "job_id": 11,
                "candidate_id": "candidate-123",
                "status": "pending"
            }]
        ],
        "profiles": [[{"resume_url": "resume.pdf"}]]
    })

    application = SimpleNamespace(
        job_id=11,
        cover_letter="I am interested in this position."
    )

    result = asyncio.run(
        applications.create_application(
            application, credentials, candidate
        )
    )

    assert result["message"] == "Application submitted successfully"
    assert result["application"]["status"] == "pending"


def test_create_application_job_not_published(
    mock_supabase, candidate, credentials
):
    mock_supabase({
        "jobs": [[]]
    })

    application = SimpleNamespace(
        job_id=11,
        cover_letter="Test"
    )

    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            applications.create_application(
                application, credentials, candidate
            )
        )

    assert exc.value.status_code == 404


def test_create_application_duplicate(
    mock_supabase, candidate, credentials
):
    mock_supabase({
        "jobs": [[{"id": 11, "status": "published"}]],
        "applications": [[{"id": 1}]]
    })

    application = SimpleNamespace(
        job_id=11,
        cover_letter="Test"
    )

    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            applications.create_application(
                application, credentials, candidate
            )
        )

    assert exc.value.status_code == 400
    assert "already applied" in exc.value.detail


def test_get_my_applications(
    mock_supabase, candidate, credentials
):
    mock_supabase({
        "applications": [[
            {"id": 1, "candidate_id": "candidate-123"},
            {"id": 2, "candidate_id": "candidate-123"}
        ]]
    })

    result = asyncio.run(
        applications.get_my_applications(
            credentials, candidate
        )
    )

    assert result["total"] == 2
    assert len(result["applications"]) == 2


# ---------- Recruiter Application Tests ----------

def test_get_received_applications(
    mock_supabase, recruiter, credentials
):
    mock_supabase({
        "jobs": [[{"id": 11}, {"id": 12}]],
        "applications": [[
            {"id": 1, "job_id": 11},
            {"id": 2, "job_id": 12}
        ]]
    })

    result = asyncio.run(
        applications.get_received_applications(
            credentials, recruiter
        )
    )

    assert result["total"] == 2


def test_update_application_status(
    mock_supabase, recruiter, credentials
):
    mock_supabase({
        "jobs": [[{"id": 11}]],
        "applications": [[
            {"id": 1, "status": "shortlisted"}
        ]]
    })

    application = SimpleNamespace(status="shortlisted")

    result = asyncio.run(
        applications.update_application_status(
            1, application, credentials, recruiter
        )
    )

    assert result["message"] == "Application status updated successfully"
    assert result["application"]["status"] == "shortlisted"


def test_update_application_not_owned(
    mock_supabase, recruiter, credentials
):
    mock_supabase({
        "jobs": [[{"id": 11}]],
        "applications": [[]]
    })

    application = SimpleNamespace(status="rejected")

    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            applications.update_application_status(
                99, application, credentials, recruiter
            )
        )

    assert exc.value.status_code == 404


# ---------- Application Detail Permission Tests ----------

def test_candidate_gets_own_application(
    mock_supabase, candidate, credentials
):
    mock_supabase({
        "profiles": [[{"role": "candidate"}]],
        "applications": [[{
            "id": 1,
            "candidate_id": "candidate-123",
            "job_id": 11
        }]]
    })

    result = asyncio.run(
        applications.get_application_details(
            1, credentials, candidate
        )
    )

    assert result["application"]["id"] == 1


def test_candidate_cannot_view_another_application(
    mock_supabase, candidate, credentials
):
    mock_supabase({
        "profiles": [[{"role": "candidate"}]],
        "applications": [[{
            "id": 1,
            "candidate_id": "another-candidate",
            "job_id": 11
        }]]
    })

    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            applications.get_application_details(
                1, credentials, candidate
            )
        )

    assert exc.value.status_code == 403


def test_recruiter_gets_own_job_application(
    mock_supabase, recruiter, credentials
):
    mock_supabase({
        "profiles": [[{"role": "recruiter"}]],
        "applications": [[{
            "id": 1,
            "candidate_id": "candidate-123",
            "job_id": 11
        }]],
        "jobs": [[{"id": 11}]]
    })

    result = asyncio.run(
        applications.get_application_details(
            1, credentials, recruiter
        )
    )

    assert result["application"]["id"] == 1


def test_recruiter_cannot_view_another_recruiters_application(
    mock_supabase, recruiter, credentials
):
    mock_supabase({
        "profiles": [[{"role": "recruiter"}]],
        "applications": [[{
            "id": 1,
            "candidate_id": "candidate-123",
            "job_id": 11
        }]],
        "jobs": [[]]
    })

    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            applications.get_application_details(
                1, credentials, recruiter
            )
        )

    assert exc.value.status_code == 403
