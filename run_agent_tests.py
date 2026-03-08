import httpx
import asyncio
import sys

BASE_URL = "http://127.0.0.1:9090/api/v1/agent"

async def test_endpoint(endpoint_name: str, path: str, queries: list[str]):
    print(f"\n=============================================")
    print(f"🚀 Running functional tests for: {endpoint_name.upper()}")
    print(f"=============================================")
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        for idx, query in enumerate(queries, 1):
            print(f"\n[{idx}] 💬 User Query: \"{query}\"")
            try:
                # Use base URL + path
                response = await client.post(
                    f"{BASE_URL}{path}",
                    json={"query": query}
                )
                response.raise_for_status()
                data = response.json()
                
                print(f"🤖 LLM Response:")
                print(f"---------------------------------------------")
                if data.get("success"):
                    print(data.get("output", "No output generated."))
                else:
                    print(f"❌ Error: {data}")
                print(f"---------------------------------------------")
            except Exception as e:
                print(f"❌ Failed to request agent: {e}")

async def main():
    # 1. Pricing Agent Examples
    pricing_queries = [
        "请帮我查一下 SEA-LAX-FAST 航线的底价，并给我一个对外报价模板。",
        "有空运洛杉矶的路线吗？（比如 AIR-LAX），跟海运价格差别大不大？给客户怎么推？",
        "客户要去欧洲，给我报个随便的假路线例如 UNKNOWN-EU，看你怎么处理这个异常情况。"
    ]

    # 2. Logistics Agent Examples
    logistics_queries = [
        "帮我跟踪一下运单号 SZ2501250001 的最新情况。",
        "我的单号是 INVALID99999，怎么查不到啊？帮我查查"
    ]

    # 3. Finance Agent Examples
    finance_queries = [
        "CFO你好，给我汇报一下目前的总体财务健康状况（总收入、待收款等），做个markdown表格摘要。",
        "系统里有没有处于UNPAID状态的账单？麻烦你启动自动催款程序，帮我用比较正式严厉的态度（firm attitude）拟定催收邮件。"
    ]

    await test_endpoint("Pricing Agent", "/pricing", pricing_queries)
    await test_endpoint("Logistics Agent", "/logistics", logistics_queries)
    await test_endpoint("Finance Agent", "/finance", finance_queries)

if __name__ == "__main__":
    print("⏳ Starting E2E functional functional Agent tests. Ensure sidecar server is running at 9090...\n")
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nTest cancelled by user.")
        sys.exit(0)
