#!/usr/bin/env python3
"""
Simplified OpenManus server for testing SSE file streaming
"""

import os
import sys
import asyncio
import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Mock the complex imports to avoid dependency issues
class MockManus:
    @classmethod
    async def create(cls):
        return cls()

    async def run(self, prompt, on_token=None):
        # Simulate file creation
        print("=== MOCK MANUS RUNNING ===")
        print(f"MockManus: Processing prompt: {prompt}")
        await asyncio.sleep(1)

        # Simulate token streaming
        for i, token in enumerate("Creating test.py file...\n"):
            if on_token:
                on_token(token)
            await asyncio.sleep(0.1)

        # Actually create a file to trigger file monitoring
        # Use the same workspace root as FileMonitor
        from app.config import config
        workspace_root = str(config.workspace_root)
        workspace_dir = os.path.join(workspace_root, self.session_id)

        os.makedirs(workspace_dir, exist_ok=True)
        file_path = os.path.join(workspace_dir, "test.py")

        print(f"MockManus: Workspace root: {workspace_root}")
        print(f"MockManus: Creating file at {file_path}")
        print(f"MockManus: Session ID: {self.session_id}")
        print(f"MockManus: Current working directory: {os.getcwd()}")

        # Write file content in chunks to trigger monitoring
        content = 'print("Hello World!")\ndef test():\n    return "success"\n'
        with open(file_path, 'w') as f:
            f.write(content)

        print("MockManus: File creation completed")

    async def cleanup(self):
        pass

    def set_session_id(self, sid):
        self.session_id = sid

# Mock logger only
class MockLogger:
    @staticmethod
    def add(sink, level="INFO"):
        return 1

    @staticmethod
    def remove(sink_id):
        pass

# Replace only the logger import
sys.modules['app.logger'] = type(sys)('mock_logger')
sys.modules['app.logger'].logger = MockLogger()

# Create mock Manus module
sys.modules['app.agent.manus'] = type(sys)('mock_manus')
sys.modules['app.agent.manus'].Manus = MockManus

# Try to import real file_monitor
try:
    import app.file_monitor
    print("Real file_monitor imported successfully")
except ImportError as e:
    print(f"Failed to import real file_monitor: {e}")
    # Fallback to mock
    class MockFileMonitor:
        def __init__(self, queue, session_id, root_path):
            self.queue = queue
            self.session_id = session_id
            self.root_path = root_path

        def start(self):
            print(f"MockFileMonitor: Started for session {self.session_id}")

        def stop(self):
            print(f"MockFileMonitor: Stopped for session {self.session_id}")

    sys.modules['app.file_monitor'] = type(sys)('mock_monitor')
    sys.modules['app.file_monitor'].FileMonitor = MockFileMonitor

# Create mock module before any imports
import sys
import types

mock_manus_module = types.ModuleType('app.agent.manus')
mock_manus_module.Manus = MockManus
sys.modules['app.agent.manus'] = mock_manus_module

# Now import the actual proxy
from app.proxy import app

if __name__ == "__main__":
    print("Starting OpenManus Test Server on http://localhost:8001")
    print("Static files served from:", os.path.join(os.path.dirname(__file__), "app", "static"))
    uvicorn.run(app, host="0.0.0.0", port=8001)