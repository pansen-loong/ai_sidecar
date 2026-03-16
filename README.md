# 🚢 Longzhou AI Sidecar (龙舟 AI 智能边车系统)

这是一个基于 `FastAPI` + `LangChain` + `LangGraph` 构建的 Python AI Agent 边车微服务引擎。
系统面向国际跨境物流场景，直连业务数据库 `ry-cb`，抽取订单、应收应付、物流轨迹等数据，再交由大语言模型生成报价建议、物流解释、财务洞察与催收文案。

---

## 📂 项目结构

```text
ai_sidecar/
├── main.py                         # FastAPI 路由入口
├── run_agent_tests.py              # 端到端联调脚本（要求 9090 已启动）
├── requirements.txt                # Python 依赖
├── scripts/
│   └── test_smoke.sh               # 本地冒烟测试脚本
├── app/
│   ├── agents/
│   │   ├── base.py                 # LLM 连接配置
│   │   ├── finance_agent.py        # 财务分析 / 催收 Agent
│   │   ├── logistics_agent.py      # 物流轨迹 / ETA / 风险 Agent
│   │   └── pricing_agent.py        # 查价 / 报价 Agent
│   └── services/
│       ├── db_service.py           # DB 查询与结构化聚合
│       └── finance_dashboard.py    # 财务图表生成
├── tests/
│   ├── test_agents.py
│   ├── test_api.py
│   └── test_db_service.py
└── static/                         # 动态生成的图表静态资源
```

---

## ⚙️ 环境配置

### 1) 准备 `.env`

```env
OPENAI_API_KEY="sk-xxxxxxxxxx"
OPENAI_API_BASE="https://api.openai.com/v1"
OPENAI_MODEL_NAME="gpt-4o"

DB_HOST="127.0.0.1"
DB_PORT=33307
DB_USER="root"
DB_PASSWORD="root"
DB_NAME="ry-cb"

# 可选：前端渲染图片时使用的公共访问前缀
SIDECAR_PUBLIC_BASE_URL="http://127.0.0.1:9090"
```

### 2) 安装依赖

```bash
pip install -r requirements.txt
```

如果你本地统一使用 conda 环境 `longzhou`，也可以直接：

```bash
conda run -n longzhou pip install -r requirements.txt
```

### 3) 启动服务

```bash
python main.py
```

默认监听：

- `http://127.0.0.1:9090`
- 健康检查：`GET /`

---

## 🤖 当前能力清单

### 1. 客服：查价 / 报价建议

- `POST /api/v1/data/pricing`
- `POST /api/v1/agent/pricing`

能力说明：
- 结合航线、同行报价、集装箱/散货档位给出结构化成本数据
- 生成面向客服或销售的 Markdown 报价建议

### 2. 客服：物流跟踪 / ETA / 风险提示

- `POST /api/v1/data/logistics`
- `POST /api/v1/agent/logistics`

结构化返回已支持：
- `events`
- `eta`
- `risk_level`
- `risk_flags`
- `latest_event`

### 3. 财务：客户 / 发货量 / 成本 / 利润分析

- `GET /api/v1/data/finance/dashboard`
- `POST /api/v1/agent/finance`

结构化 dashboard 返回已支持：
- `overview`（收入 / 成本 / 毛利 / 毛利率）
- `client_financials`
- `route_financials`
- `charts`
- `summary`

当前动态图表包括：
- 客户价值画像
- 客户单量对比
- 客户毛利对比
- 路线吞吐量与货量流向
- 路线毛利对比
- 应收账款健康分布
- 收入成本对比

### 4. 财务：自动催账 / 订单财务联动

- `POST /api/v1/data/finance/debt-collection`
- `POST /api/v1/agent/finance/debt-collection`
- `GET /api/v1/data/finance/orders/{order_id}/ledger`

能力说明：
- 生成温和 / 正式 / 紧急三种催收建议
- 输出未付应收账单列表
- 将订单的 AR / AP / 毛利直接聚合到单票财务联动视图

---

## 🔌 前端友好接口

### 获取能力清单

```http
GET /api/v1/capabilities
```

### 查价结构化接口

```http
POST /api/v1/data/pricing
Content-Type: application/json

{
  "route": "SEA-LAX-FAST"
}
```

### 物流结构化接口

```http
POST /api/v1/data/logistics
Content-Type: application/json

{
  "waybill": "SZ2501250001"
}
```

### 财务 dashboard 接口

```http
GET /api/v1/data/finance/dashboard
```

### 催收数据接口

```http
POST /api/v1/data/finance/debt-collection
Content-Type: application/json

{
  "attitude": "firm"
}
```

### AI 催收建议接口

```http
POST /api/v1/agent/finance/debt-collection
Content-Type: application/json

{
  "attitude": "urgent"
}
```

### 订单财务联动接口

```http
GET /api/v1/data/finance/orders/950001/ledger
```

---

## 🧪 测试说明

### 1) 单元 / 接口测试

```bash
pytest -q
```

或在统一 conda 环境里执行：

```bash
conda run -n longzhou pytest -q
```

### 2) 冒烟测试脚本

```bash
./scripts/test_smoke.sh
```

这个脚本会：
- 优先使用 `conda run -n longzhou pytest -q`
- 如果本机没有 conda，则回退到 `python -m pytest -q`

### 3) E2E 联调脚本

```bash
python run_agent_tests.py
```

> 注意：这一步要求 `main.py` 已经启动在 `9090`。

---

## ✅ 最近一轮能力补充（2026-03-16）

本轮补充完成：

- 物流结构化数据增加 `ETA / risk_level / risk_flags`
- 财务 dashboard 增加 `收入 / 成本 / 毛利 / 毛利率`
- 财务动态图表增加客户毛利、路线毛利、收入成本对比
- 新增订单财务联动接口 `/api/v1/data/finance/orders/{order_id}/ledger`
- 新增专门的 AI 催收接口 `/api/v1/agent/finance/debt-collection`
- 新增本地冒烟测试脚本 `scripts/test_smoke.sh`

