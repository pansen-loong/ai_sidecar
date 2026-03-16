import os
import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.agents.pricing_agent import PricingAgent
from app.agents.logistics_agent import LogisticsAgent
from app.agents.finance_agent import FinanceAgent
from app.services.db_service import DBService
from app.services.finance_dashboard import build_financial_dashboard

# Create static directory if it doesn't exist
os.makedirs("static", exist_ok=True)

app = FastAPI(
    title="Longzhou AI Sidecar MVP",
    version="1.0.0",
    description="Sidecar FastAPI with Longzhou Core Agents (Pricing, Logistics, Finance)"
)

app.mount("/static", StaticFiles(directory="static"), name="static")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class AgentRequest(BaseModel):
    query: str = Field(..., description="Natural language query for the agent")

class PricingDataRequest(BaseModel):
    route: str = Field(..., description="Route code or route name, e.g. SEA-LAX-FAST")

class LogisticsDataRequest(BaseModel):
    waybill: str = Field(..., description="Waybill number, e.g. SZ2501250001")

class DebtCollectionRequest(BaseModel):
    attitude: str = Field(default="polite", description="Collection tone, e.g. polite/firm/urgent")

pricing_agent = PricingAgent()
logistics_agent = LogisticsAgent()
finance_agent = FinanceAgent()

COLLECTION_ATTITUDE_LABELS = {
    "polite": "温和",
    "firm": "正式",
    "urgent": "紧急",
}

def build_collection_query(attitude: str) -> str:
    normalized = (attitude or "polite").lower()
    prompt_map = {
        "polite": "请基于当前未收账款，生成温和语气的催收建议、沟通话术和邮件模板。先概述欠款客户，再给出适合首次提醒的催收邮件。",
        "firm": "请基于当前未收账款，生成正式且坚定的催收建议与邮件模板。先汇总欠款客户，再给出适用于财务正式催款的邮件模板与内部跟进建议。",
        "urgent": "请基于当前未收账款，生成紧急催收建议、升级处理方案和邮件模板。请强调逾期风险、最后期限、暂停合作与法务升级等后续动作。",
    }
    return prompt_map.get(normalized, prompt_map["polite"])

def build_agent_response(agent: str, output: str, extra: dict | None = None):
    payload = {
        "success": True,
        "agent": agent,
        "output": output,
        "output_markdown": output,
    }
    if extra:
        payload.update(extra)
    return payload

@app.get("/")
def health_check():
    return {"status": "ok", "service": "longzhou-ai-sidecar", "version": "1.1.0"}

@app.get("/api/v1/capabilities")
def capabilities():
    return {
        "success": True,
        "service": "longzhou-ai-sidecar",
        "agents": [
            {
                "name": "pricing",
                "agent_endpoint": "/api/v1/agent/pricing",
                "data_endpoint": "/api/v1/data/pricing",
                "description": "航线报价分析与策略建议",
            },
            {
                "name": "logistics",
                "agent_endpoint": "/api/v1/agent/logistics",
                "data_endpoint": "/api/v1/data/logistics",
                "description": "运单轨迹查询与风险提示",
            },
            {
                "name": "finance",
                "agent_endpoint": "/api/v1/agent/finance",
                "dashboard_endpoint": "/api/v1/data/finance/dashboard",
                "collection_endpoint": "/api/v1/data/finance/debt-collection",
                "collection_agent_endpoint": "/api/v1/agent/finance/debt-collection",
                "order_ledger_endpoint": "/api/v1/data/finance/orders/{order_id}/ledger",
                "description": "财务驾驶舱分析、图表与催收建议",
            },
        ],
    }

@app.post("/api/v1/agent/pricing")
async def chat_pricing(request: AgentRequest):
    result = await pricing_agent.invoke(request.query)
    return build_agent_response("pricing", result["output"])

@app.post("/api/v1/agent/logistics")
async def chat_logistics(request: AgentRequest):
    result = await logistics_agent.invoke(request.query)
    return build_agent_response("logistics", result["output"])

@app.post("/api/v1/agent/finance")
async def chat_finance(request: AgentRequest):
    result = await finance_agent.invoke(request.query)
    return build_agent_response("finance", result["output"])

@app.post("/api/v1/agent/finance/debt-collection")
async def chat_finance_debt_collection(request: DebtCollectionRequest):
    normalized_attitude = (request.attitude or "polite").lower()
    result = await finance_agent.invoke(build_collection_query(normalized_attitude))
    return build_agent_response(
        "finance",
        result["output"],
        extra={
            "requested_attitude": normalized_attitude,
            "attitude_label": COLLECTION_ATTITUDE_LABELS.get(normalized_attitude, COLLECTION_ATTITUDE_LABELS["polite"]),
        },
    )

@app.post("/api/v1/data/pricing")
def pricing_data(request: PricingDataRequest):
    data = DBService.get_pricing_data(request.route)
    return {"success": "error" not in data, "agent": "pricing", "data": data}

@app.post("/api/v1/data/logistics")
def logistics_data(request: LogisticsDataRequest):
    data = DBService.get_tracking_info(request.waybill)
    return {"success": "error" not in data, "agent": "logistics", "data": data}

@app.get("/api/v1/data/finance/dashboard")
def finance_dashboard(request: Request):
    base_url = str(request.base_url).rstrip("/")
    data = build_financial_dashboard(base_url=base_url)
    return {"success": "error" not in data, "agent": "finance", "data": data}

@app.get("/api/v1/data/finance/orders/{order_id}/ledger")
def finance_order_ledger(order_id: int):
    data = DBService.get_order_finance_ledger(order_id)
    return {"success": "error" not in data, "agent": "finance", "data": data}

@app.post("/api/v1/data/finance/debt-collection")
def finance_debt_collection(request: DebtCollectionRequest):
    data = {
        "unpaid_invoices": DBService.get_outstanding_invoices(),
        "requested_attitude": request.attitude,
    }
    return {"success": True, "agent": "finance", "data": data}

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=9090, reload=True)
