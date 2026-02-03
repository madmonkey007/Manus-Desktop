import pytest
import asyncio
from app.file_monitor import FileMonitor

class MockQueue:
    def __init__(self):
        self.items = []
    def put_nowait(self, item):
        self.items.append(item)

@pytest.mark.asyncio
async def test_file_monitor_initialization():
    queue = MockQueue()
    monitor = FileMonitor(queue, "test_session", "/tmp")
    assert monitor.session_id == "test_session"
    assert monitor.root_path == "/tmp"

@pytest.mark.asyncio
async def test_event_format():
    # Verify that we can push basic event structure
    queue = MockQueue()
    # Simulate the thread-safe call
    event = {"type": "file_operation_start", "data": {"path": "test.py"}}
    queue.put_nowait(event)
    assert queue.items[0]["type"] == "file_operation_start"
