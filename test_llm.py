import asyncio
import sys
sys.path.insert(0, 'D:/manus/openmanus')

from app.llm import LLM
from app.schema import Message

async def test_llm():
    print("Creating LLM instance...")
    llm = LLM()
    print(f"LLM config: model={llm.model}, base_url={llm.base_url}")

    print("\nTesting ask_tool call...")
    try:
        response = await llm.ask_tool(
            messages=[Message.user_message("hello")],
            tools=None,
            tool_choice=None,
            timeout=30,
        )
        print(f"\nResponse received: {response}")
    except Exception as e:
        print(f"\nError: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_llm())
