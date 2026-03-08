import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock
import sys
import os

# Add parent directory to path to import main
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from main import app, pricing_agent, logistics_agent, finance_agent

client = TestClient(app)

@pytest.fixture
def mock_agents(monkeypatch):
    """Mock the invoke method of all agents so we don't need real API keys during tests."""
    monkeypatch.setattr(pricing_agent, "invoke", AsyncMock(return_value={"output": "Mocked pricing response"}))
    monkeypatch.setattr(logistics_agent, "invoke", AsyncMock(return_value={"output": "Mocked logistics response"}))
    monkeypatch.setattr(finance_agent, "invoke", AsyncMock(return_value={"output": "Mocked finance response"}))

def test_health_check():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["service"] == "longzhou-ai-sidecar"

def test_chat_pricing(mock_agents):
    response = client.post("/api/v1/agent/pricing", json={"query": "运费查询 SEA-LAX-FAST"})
    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["output"] == "Mocked pricing response"

def test_chat_logistics(mock_agents):
    response = client.post("/api/v1/agent/logistics", json={"query": "物流 SZ2501250001"})
    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["output"] == "Mocked logistics response"

def test_chat_finance(mock_agents):
    response = client.post("/api/v1/agent/finance", json={"query": "生成财务简报"})
    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["output"] == "Mocked finance response"
