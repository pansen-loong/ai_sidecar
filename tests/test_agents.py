import pytest
import json
from app.agents.pricing_agent import PricingAgent, get_route_pricing
from app.agents.logistics_agent import LogisticsAgent, track_shipment
from app.agents.finance_agent import FinanceAgent, generate_financial_summary, trigger_debt_collection

def test_pricing_tool():
    result_str = get_route_pricing.invoke({"route": "SEA-LAX-FAST"})
    result = json.loads(result_str)
    assert "matched_route" in result
    assert result["matched_route"] == "SEA-LAX-FAST"

def test_pricing_agent_init():
    agent = PricingAgent()
    assert agent.system_prompt is not None
    assert len(agent.tools) == 1
    assert agent.tools[0].name == "get_route_pricing"

def test_logistics_tool():
    result_str = track_shipment.invoke({"waybill": "SZ2501250001"})
    result = json.loads(result_str)
    assert "status" in result

def test_logistics_agent_init():
    agent = LogisticsAgent()
    assert agent.system_prompt is not None
    assert len(agent.tools) == 1
    assert agent.tools[0].name == "track_shipment"

def test_finance_tools():
    summary_str = generate_financial_summary.invoke({})
    summary = json.loads(summary_str)
    assert "overview" in summary
    
    collection_str = trigger_debt_collection.invoke({"attitude": "polite"})
    collection = json.loads(collection_str)
    assert "unpaid_invoices" in collection
    assert collection["requested_attitude"] == "polite"

def test_finance_agent_init():
    agent = FinanceAgent()
    assert agent.system_prompt is not None
    assert len(agent.tools) == 2
    tool_names = [tool.name for tool in agent.tools]
    assert "generate_financial_summary" in tool_names
    assert "trigger_debt_collection" in tool_names
