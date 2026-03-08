import os
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import os

from app.agents.pricing_agent import PricingAgent
from app.agents.logistics_agent import LogisticsAgent
from app.agents.finance_agent import FinanceAgent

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

pricing_agent = PricingAgent()
logistics_agent = LogisticsAgent()
finance_agent = FinanceAgent()

@app.get("/")
def health_check():
    return {"status": "ok", "service": "longzhou-ai-sidecar"}

@app.post("/api/v1/agent/pricing")
async def chat_pricing(request: AgentRequest):
    result = await pricing_agent.invoke(request.query)
    return {"success": True, "output": result["output"]}

@app.post("/api/v1/agent/logistics")
async def chat_logistics(request: AgentRequest):
    result = await logistics_agent.invoke(request.query)
    return {"success": True, "output": result["output"]}

@app.post("/api/v1/agent/finance")
async def chat_finance(request: AgentRequest):
    result = await finance_agent.invoke(request.query)
    return {"success": True, "output": result["output"]}

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=9090, reload=True)
