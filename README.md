# 🚢 Longzhou AI Sidecar (龙舟 AI 智能边车系统)

这是一个基于 `FastAPI` + `LangChain` + `LangGraph` 构建的 Python AI Agent 边车微服务引擎。
系统专门为国际跨境物流（如货代、海/空运）业务量身定制，通过 PyMySQL **直连业务线真实的本地 MySQL 数据库**（`ry-cb`），直接提取订单、资金、运单轨迹等真实数据，再交由大语言模型（LLM）进行智能分析、生成洞察与制定策略。

---

## 📂 项目工程结构说明
```text
ai_sidecar/
├── main.py                     # 核心服务启动入口（FastAPI 路由及启动项）
├── run_agent_tests.py          # E2E 自动化端到端功能测试脚本
├── requirements.txt            # Python 核心依赖及配置（含 LangChain, FastAPI等）
├── .env                        # [部署前需配] 配置文件：存放数据库链接及LLM鉴权信息
├── app/                        # 核心业务逻辑架构模块
│   ├── agents/                 # AI Agents 层（智能体集群）
│   │   ├── base.py             # 基础抽象：初始化 OpenAI Client 连接点
│   │   ├── finance_agent.py    # CFO 级财务分析总监 AI
│   │   ├── logistics_agent.py  # 运单追踪与异常管家客服 AI
│   │   └── pricing_agent.py    # 底价成本透视与极速报价 AI
│   └── services/               # 基础设施服务层
│       └── db_service.py       # DB 封装：安全的 pymysql 连接池与 SQL 函数逻辑
├── tests/                      # 单元测试模块 (Pytest 驱动)
│   ├── test_agents.py          # 验证各 Agent 对返回值的断言拦截
│   ├── test_api.py             # HTTP 接口层健康测试
│   └── test_db_service.py      # 数据库功能验证测试
└── static/                     # 输出目录：由 matplotlib 自动分析挂载在 9090 的独立财务大屏图表
```

---

## ⚙️ 完整部署与使用指南

### 步骤 1：准备环境与配置
1. 请确保当前环境安装了 `Python 3.10+` 和支持业务数据查询的 `MySQL / MariaDB`。
2. 在项目根目录下创建 `.env` 文件，请填入**真实兼容 OpenAI 接口规范的 API**（硅基流动/通义千问/月之暗面等均可）：
   ```env
   OPENAI_API_KEY="sk-xxxxxxxxxx"
   OPENAI_API_BASE="https://api.openai.com/v1"  # 或所使用大模型厂商的 API 地址
   OPENAI_MODEL_NAME="gpt-4o"                 # 选择具有强大函数调用(ToolCall)能力的主力模型

   # 【务必指向真实物流数据库以确保大模型生出实时洞见】
   DB_HOST="127.0.0.1"
   DB_PORT=33307
   DB_USER="root"
   DB_PASSWORD="root"
   DB_NAME="ry-cb"
   
   # （可选）开启 LangSmith 全程追踪调试链路
   LANGCHAIN_TRACING_V2="true"
   LANGCHAIN_API_KEY="lsv2_pt_xxxxxxx"
   LANGCHAIN_PROJECT="longzhou-agent"
   ```

### 步骤 2：安装依赖包
激活你的 Python 虚拟环境，并安装：
```bash
pip install -r requirements.txt
```
*(注意：若在 Linux 产线环境，CFO Agent 进行财务大盘生图时会自动匹配读取 `Noto Sans CJK SC` 或 `DejaVu Sans` 字体防中文乱码)*

### 步骤 3：启动边车服务
使用以下命令启动 API 守护进程。
```bash
python main.py
# (生产环境建议使用：nohup python main.py > sidecar.log 2>&1 &)
```
服务将在本机 `http://0.0.0.0:9090` 即刻就绪。
（*在启动过程中系统会自动挂载 `/static` 路由，用于提供图表静态文件映射下载能*力）

---

## 🤖 核心 Agent 模块功能说明

本项目集成了三个行业顶尖的重度 AI Agent，它们均由底层的 `LangGraph` 状态机接管多轮工具调用，极其稳固：

### 1. 查价/报价专家 (Pricing Agent)
- **接口端点**：`POST /api/v1/agent/pricing`
- **挂载工具**：`get_route_pricing`
- **功能特点**：专治“海空运盲目报价”。当销售抛来模糊路线（如 `SEA-LAX`)，AI 自动穿透查询底层 `cb_route` 配置的同行底价与我司内部成本。深度换算 20GP、40HQ 和 LCL(按方/按KG) 等维度的竞争价格，以强说服力的 Markdown 向业务员建议“主推哪个利润点（毛利%）”，彻底消灭亏本接单。

### 2. 物流运程管家 (Logistics Agent)
- **接口端点**：`POST /api/v1/agent/logistics`
- **挂载工具**：`track_shipment`
- **功能特点**：自带“火眼金睛防伪鉴权”的客服 AI。拦截用户乱编的“INVALID”胡言乱语；对真实单号，它将顺藤摸瓜直达 `cb_tracking_event`，抽取全生命周期节点计算 ETA（预计到达），并智能侦破延误、异常甚至海关查验等潜在风险，吐出高质量对客话术。

### 3. CFO/智能账单催收长 (Finance Agent)
- **接口端点**：`POST /api/v1/agent/finance`
- **挂载工具**：`generate_financial_summary`, `trigger_debt_collection`
- **功能特点**：系统的“最强心脏”。能从 `cb_order`, `cb_charge`, `cb_client` 深扒应收（AR）、订单频次及发货量。
  - **动态生图能力**：它会自动启动 Python 原生的 Matplotlib 矩阵，为你生成精美的「客户价值画像(气泡图)」、「航线吞吐吨方双色排榜」、「应收资金健康度(饼图)」及「客单聚合分布表」。
  - **深度业务预警**：一旦发现缺乏 AP 成本项，CFO还会毫不客气地向上报警。
  - **自动催收**：能识别账龄超期的死账客商，自动执行指定冷热语气（警告/法务介入/礼貌推进）分发追债邮件模板。

---

## 🧪 测试模块使用说明

为了确保 AI 底层基建（大模型参数 / API连通度 / SQL语法）一切完好，项目内封了两层金钟罩测试：

### 1) 架构级单元断言测试 (Pytest)
纯无头环境。它屏蔽了大语言模型调用的天价消耗，全程使用模拟（Mock）数据阻断真实请求。专门用来严谨测试 FastAPI 接口能否正常流转参数以及 DB 查询执行返回值的结构体是否吻合。
```bash
pytest -v
# 输出通过即代表网络框架与代码逻辑 100% 安全
```

### 2) 大模型端到端(E2E)功能测试脚本
**最直观，最强悍的武器。** 此脚本要求真实系统端口处于 `9090` 运行状态。它会向当前正在运行的服务连环发射几十条经过设计的刁钻 Prompt 提问：
*(包含诸如：让我挣一点点运费的策略、乱查 INVALID 单号看模型是否暴走、强制 CFO 去追债...等等)*
```bash
# 请先确保 main.py 正在 9090 运行
python run_agent_tests.py
```
