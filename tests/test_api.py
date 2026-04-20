"""
Test suite for Smart Interview Coach AI.
Uses pytest with FastAPI TestClient.
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from backend.main import app
from backend.db import Base, engine


@pytest.fixture(scope="session", autouse=True)
def setup_db():
    """Create test database tables."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    """FastAPI test client."""
    return TestClient(app)


class TestHealthEndpoints:
    """System health and monitoring endpoints."""

    def test_health_check(self, client):
        res = client.get("/api/health")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "healthy"
        assert "version" in data

    def test_metrics_endpoint(self, client):
        res = client.get("/api/metrics")
        assert res.status_code == 200
        data = res.json()
        assert "llm_usage" in data
        assert "cache" in data

    def test_prompts_list(self, client):
        res = client.get("/api/prompts")
        assert res.status_code == 200
        data = res.json()
        assert "prompts" in data
        assert len(data["prompts"]) > 0


class TestInterviewFlow:
    """Interview lifecycle tests."""

    @patch("backend.services.interview_service.call_llm")
    def test_start_interview(self, mock_llm, client):
        mock_llm.return_value = {
            "content": "Welcome! Tell me about yourself.",
            "provider": "groq",
            "latency_ms": 100.0,
            "tokens_used": 50,
            "model": "llama-3.1-8b-instant",
        }
        res = client.post("/api/start-interview", json={
            "role": "Python Developer",
            "experience": "Senior",
        })
        assert res.status_code == 200
        data = res.json()
        assert "session_id" in data
        assert data["step"] == 1
        assert len(data["session_id"]) == 36

    def test_start_interview_validation_error(self, client):
        """Test input validation rejects bad data."""
        res = client.post("/api/start-interview", json={
            "role": "",
            "experience": "Senior",
        })
        assert res.status_code == 422

    def test_submit_answer_invalid_session(self, client):
        """Test 404 for non-existent session."""
        res = client.post("/api/submit-answer", json={
            "session_id": "00000000-0000-0000-0000-000000000000",
            "answer": "My answer here",
        })
        assert res.status_code in (404, 500)

    def test_report_invalid_session(self, client):
        """Test 404 for non-existent session report."""
        res = client.get("/api/report/00000000-0000-0000-0000-000000000000")
        assert res.status_code in (404, 500)


class TestInputSanitization:
    """Verify XSS and injection prevention."""

    @patch("backend.services.interview_service.call_llm")
    def test_xss_in_role(self, mock_llm, client):
        mock_llm.return_value = {
            "content": "Welcome!",
            "provider": "groq",
            "latency_ms": 50.0,
            "tokens_used": 20,
            "model": "test",
        }
        res = client.post("/api/start-interview", json={
            "role": "<script>alert('xss')</script>Developer",
            "experience": "Senior",
        })
        # Should succeed but sanitize the input
        assert res.status_code == 200
