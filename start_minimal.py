#!/usr/bin/env python3
"""
Minimal OpenManus server for testing streaming functionality
"""

import os
import sys

# Set up Python path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

print("Starting minimal OpenManus server...")
print(f"Project root: {project_root}")

# Try to disable problematic imports
class MockSandboxClient:
    pass

class MockSandbox:
    pass

# Monkey patch problematic modules
sys.modules['app.sandbox.client'] = type(sys)('mock_client')
sys.modules['app.sandbox.client'].SANDBOX_CLIENT = MockSandboxClient()

sys.modules['app.sandbox.core.sandbox'] = type(sys)('mock_sandbox')
sys.modules['app.sandbox.core.sandbox'].DockerSandbox = MockSandbox

# Mock Manus to avoid complex agent initialization
class MockManus:
    @classmethod
    async def create(cls):
        return cls()

    async def run(self, prompt, on_token=None):
        print(f"MockManus processing: {prompt}")
        # Simulate streaming response
        response = "I'll create a test.py file for you."
        for char in response:
            if on_token:
                on_token(char)
            await asyncio.sleep(0.01)
        print("MockManus completed")

    async def cleanup(self):
        pass

    def set_session_id(self, sid):
        self.session_id = sid

# Mock the Manus module
sys.modules['app.agent.manus'] = type(sys)('mock_manus')
sys.modules['app.agent.manus'].Manus = MockManus

# Mock logger
class MockLogger:
    @staticmethod
    def add(sink, level="INFO"):
        return 1
    @staticmethod
    def remove(sink_id):
        pass

sys.modules['app.logger'] = type(sys)('mock_logger')
sys.modules['app.logger'].logger = MockLogger()

import asyncio
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

app = FastAPI()

# Mount static files
app.mount("/static", StaticFiles(directory=os.path.join(project_root, "app", "static")), name="static")

@app.get("/", response_class=HTMLResponse)
async def root():
    return """
    <html>
    <head><title>OpenManus Test</title></head>
    <body>
        <h1>OpenManus Streaming Test</h1>
        <p>Server is running! Go to <a href="/ui">/ui</a> for the interface.</p>
        <p>Or use the test endpoint: <a href="/manus/run_sse?prompt=test&sid=test">/manus/run_sse</a></p>
    </body>
    </html>
    """

# Simple redirect to UI
@app.get("/ui", response_class=HTMLResponse)
async def ui():
    # Try to load the UI file
    ui_path = os.path.join(project_root, "app", "static", "manus.html")
    try:
        with open(ui_path, "r", encoding="utf-8") as f:
            content = f.read()
        return content
    except FileNotFoundError:
        return """
        <html>
        <head><title>OpenManus UI</title></head>
        <body>
            <h1>OpenManus</h1>
            <p>UI file not found, but server is running!</p>
            <p>Test the streaming endpoint: <a href="/manus/run_sse?prompt=test&sid=test">Test Streaming</a></p>
        </body>
        </html>
        """

# Import and use the streaming functionality
from app.proxy import _sse_gen

@app.get("/manus/run_sse")
async def manus_run_sse(prompt: str, sid: str = "default"):
    """Mock SSE endpoint for testing"""
    import asyncio
    from app.file_monitor import FileMonitor

    print(f"SSE request: prompt={prompt}, sid={sid}")

    # Create mock queue and monitor
    queue = asyncio.Queue()

    # Start file monitor
    monitor = FileMonitor(queue, sid, os.path.join(project_root, "workspace"))
    monitor.start()

    # Create mock agent
    agent = await MockManus.create()
    agent.set_session_id(sid)

    # Run agent in background
    async def runner():
        try:
            # Simulate agent response
            current_response = ""
            def on_token(token: str):
                nonlocal current_response
                current_response += token
                queue.put_nowait({"type": "answer_chunk", "text": token})

            await agent.run(prompt, on_token=on_token)
            queue.put_nowait({"type": "status", "value": "done"})

        except Exception as e:
            queue.put_nowait({"type": "error", "message": str(e)})
        finally:
            monitor.stop()

    asyncio.create_task(runner())

    # Return SSE response
    from fastapi.responses import StreamingResponse
    return StreamingResponse(
        _sse_gen(queue, asyncio.Event()),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )

if __name__ == "__main__":
    import uvicorn
    print("Minimal OpenManus server starting...")
    print("Visit http://localhost:8001/ui to test the streaming functionality")
    uvicorn.run(app, host="0.0.0.0", port=8001)