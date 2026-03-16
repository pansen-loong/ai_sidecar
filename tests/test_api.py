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
    assert response.json()["version"] == "1.1.0"

def test_chat_pricing(mock_agents):
    response = client.post("/api/v1/agent/pricing", json={"query": "运费查询 SEA-LAX-FAST"})
    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["agent"] == "pricing"
    assert response.json()["output"] == "Mocked pricing response"
    assert response.json()["output_markdown"] == "Mocked pricing response"

def test_chat_logistics(mock_agents):
    response = client.post("/api/v1/agent/logistics", json={"query": "物流 SZ2501250001"})
    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["agent"] == "logistics"
    assert response.json()["output"] == "Mocked logistics response"

def test_chat_finance(mock_agents):
    response = client.post("/api/v1/agent/finance", json={"query": "生成财务简报"})
    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["agent"] == "finance"
    assert response.json()["output"] == "Mocked finance response"

def test_capabilities():
    response = client.get("/api/v1/capabilities")
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert len(body["agents"]) == 3

def test_pricing_data(monkeypatch):
    monkeypatch.setattr(
        "main.DBService.get_pricing_data",
        lambda route: {"matched_route": route, "route_name": "测试航线", "config": "{}"},
    )
    response = client.post("/api/v1/data/pricing", json={"route": "SEA-LAX-FAST"})
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["agent"] == "pricing"
    assert body["data"]["matched_route"] == "SEA-LAX-FAST"

def test_logistics_data(monkeypatch):
    monkeypatch.setattr(
        "main.DBService.get_tracking_info",
        lambda waybill: {"waybill_no": waybill, "status": "MANIFEST", "events": [], "eta": "2026-03-18 12:00:00", "risk_level": "low", "risk_flags": []},
    )
    response = client.post("/api/v1/data/logistics", json={"waybill": "SZ2501250001"})
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["agent"] == "logistics"
    assert body["data"]["waybill_no"] == "SZ2501250001"

def test_finance_dashboard(monkeypatch):
    monkeypatch.setattr(
        "main.build_financial_dashboard",
        lambda base_url=None: {
            "overview": {"total_paid_revenue": 100, "total_unpaid_revenue": 20, "total_cost": 60, "gross_profit": 40},
            "charts": [{"key": "ar_health", "url": f"{base_url}/static/chart_ar_health.png"}],
            "chart_urls": [f"{base_url}/static/chart_ar_health.png"],
            "summary": {"chart_count": 1, "gross_profit": 40},
        },
    )
    response = client.get("/api/v1/data/finance/dashboard")
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["agent"] == "finance"
    assert body["data"]["summary"]["chart_count"] == 1

def test_finance_debt_collection(monkeypatch):
    monkeypatch.setattr(
        "main.DBService.get_outstanding_invoices",
        lambda: [{"charge_id": 1, "client_name": "A", "amount_due": 12.3}],
    )
    response = client.post("/api/v1/data/finance/debt-collection", json={"attitude": "firm"})
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["agent"] == "finance"
    assert body["data"]["requested_attitude"] == "firm"
    assert len(body["data"]["unpaid_invoices"]) == 1


def test_chat_finance_debt_collection(mock_agents):
    response = client.post("/api/v1/agent/finance/debt-collection", json={"attitude": "urgent"})
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["agent"] == "finance"
    assert body["output"] == "Mocked finance response"
    assert body["requested_attitude"] == "urgent"
    assert body["attitude_label"] == "紧急"


def test_finance_order_ledger(monkeypatch):
    monkeypatch.setattr(
        "main.DBService.get_order_finance_ledger",
        lambda order_id: {"order_id": order_id, "route": "SEA-LAX-FAST", "totals": {"ar_total": 100, "ap_total": 60, "gross_profit": 40}, "ar_charges": [], "ap_charges": []},
    )
    response = client.get("/api/v1/data/finance/orders/950001/ledger")
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["agent"] == "finance"
    assert body["data"]["totals"]["gross_profit"] == 40
