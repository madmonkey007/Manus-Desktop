import pytest
import json
import asyncio
import sys
import os

# 动态添加项目根目录到路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.proxy import _parse_tool_events, _extract_phases_from_plan

def test_parse_tool_events_basic():
    """测试基础工具事件解析"""
    # Fix: The parser expects specific log patterns from loguru/app
    logs1 = ["2026-01-16 | INFO | app.agent.toolcall:execute_tool:180 - 🔧 Activating tool: 'str_replace_editor'..."]
    events1 = _parse_tool_events(logs1)
    assert len(events1) == 1
    assert events1[0]["tool"] == "str_replace_editor"
    assert events1[0]["status"] == "running"
    
    logs2 = ["2026-01-16 | INFO | app.agent.toolcall:act:150 - 🎯 Tool 'str_replace_editor' completed its mission!"]
    events2 = _parse_tool_events(logs2)
    # Note: _parse_tool_events currently returns a NEW list of events for the provided logs
    # But it has logic to find and update 'running' events in the SAME list if they exist.
    # To test completion, we need both logs in the same call or handle the update logic.
    combined_events = _parse_tool_events(logs1 + logs2)
    assert any(ev.get("status") == "completed" for ev in combined_events)

def test_extract_phases_from_plan():
    """测试从规划文本中提取阶段"""
    plan_text = """
### Phase 1: Initialize Project
- [ ] Create directory structure
- [ ] Setup config files
### Phase 2: Implementation
- [ ] Write core logic
Files created successfully.
"""
    phases = _extract_phases_from_plan(plan_text)
    assert len(phases) == 2
    assert phases[0]["title"] == "Initialize Project"
    assert len(phases[0]["steps"]) == 2
    assert phases[1]["title"] == "Implementation"

def test_file_event_bus_parsing():
    """测试日志总线协议解析"""
    logs = ['[FILE_EVENT_BUS] {"type": "file_operation_start", "data": {"path": "test.py"}}']
    events = _parse_tool_events(logs)
    assert len(events) == 1
    assert events[0]["type"] == "file_operation_start"
    assert events[0]["data"]["path"] == "test.py"

@pytest.mark.asyncio
async def test_sse_generator_mock():
    """测试SSE生成器逻辑"""
    from app.proxy import _sse_gen
    queue = asyncio.Queue()
    done = asyncio.Event()
    
    # Push a test item
    queue.put_nowait({"type": "test"})
    done.set()
    
    gen = _sse_gen(queue, done)
    results = []
    async for item in gen:
        results.append(item)
    
    assert len(results) >= 2 # data: ... and data: {"type":"end"}
    assert "test" in results[0]
    assert "end" in results[-1]
