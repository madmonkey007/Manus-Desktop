import asyncio
import base64
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict

import httpx
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import (
    HTMLResponse,
    RedirectResponse,
    Response,
    StreamingResponse,
)
from fastapi.staticfiles import StaticFiles

from app.agent.planning_manus import PlanningManus
from app.agent.planning_manus_v2_direct import PlanningManusV2Direct
from app.config import PROJECT_ROOT, CompactionSettings, SkillSettings
from app.config import config
from app.config import config as app_config
from app.file_monitor import FileMonitor
from app.logger import logger

# Fix for Playwright on Windows - use SelectorEventLoop
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 添加认证中间件（临时禁用用于测试）
# from app.auth.middleware import auth_middleware
# app.middleware("http")(auth_middleware)

app.mount(
    "/static",
    StaticFiles(directory=str(PROJECT_ROOT / "app" / "static")),
    name="static",
)
app.mount(
    "/workspace",
    StaticFiles(directory=str(app_config.workspace_root)),
    name="workspace",
)

upstream_base_url = os.getenv("ONEAPI_BASE_URL", "http://10.141.103.6:3000/v1").rstrip(
    "/"
)
upstream_api_key = os.getenv("ONEAPI_API_KEY", config.llm["default"].api_key)
headers = {
    "Authorization": f"Bearer {upstream_api_key}",
    "Content-Type": "application/json",
}


@app.get("/", response_class=HTMLResponse)
async def index_redirect():
    return RedirectResponse(url="/ui")


@app.get("/ui", response_class=HTMLResponse)
async def ui():
    css_v = int(time.time())
    html_path = PROJECT_ROOT / "app" / "static" / "manus.html"
    try:
        with open(html_path, "r", encoding="utf-8") as f:
            html = f.read()
    except:
        html = "<html><body>UI Load Error</body></html>"
    return html.replace("{css_v}", str(css_v)).replace(
        "{model_default}", config.llm["default"].model
    )


@app.get("/login", response_class=HTMLResponse)
async def login_page():
    """登录页面"""
    html_path = PROJECT_ROOT / "app" / "static" / "login.html"
    try:
        with open(html_path, "r", encoding="utf-8") as f:
            html = f.read()
    except:
        html = "<html><body>Login Page Load Error</body></html>"
    return html


async def _sse_gen(queue: "asyncio.Queue[dict]", done_event: asyncio.Event):
    """
    SSE 事件生成器

    改进：
    1. 增加超时时间到 2 秒（从 0.1 秒），减少频繁超时导致的 SSE 错误
    2. 添加心跳机制，每 10 秒发送一次注释保持连接活跃
    """
    last_heartbeat = time.time()

    try:
        while not done_event.is_set() or not queue.empty():
            try:
                # 增加超时时间，减少频繁的超时重试
                item = await asyncio.wait_for(queue.get(), timeout=2.0)
                yield f"data: {json.dumps(item, ensure_ascii=False)}\n\n"
                last_heartbeat = time.time()
            except asyncio.TimeoutError:
                # 超时时发送心跳注释，保持连接活跃
                current_time = time.time()
                if current_time - last_heartbeat > 10:
                    yield ": heartbeat\n\n"
                    last_heartbeat = current_time
                continue
    finally:
        yield 'data: {"type":"end"}\n\n'


def _parse_tool_events(logs: list[str]) -> list[dict]:
    events = []
    full_context = "".join(logs)

    # 用于累积planning_with_files工具的多行输出
    planning_output_buffer = []
    in_planning_output = False

    # 防止重复解析phases的标志位
    phases_init_parsed = False

    for ln in logs:
        # 0. Capture File Events from Event Bus
        if "[FILE_EVENT_BUS]" in ln:
            try:
                raw_json = ln.split("[FILE_EVENT_BUS]")[1].strip()
                events.append(json.loads(raw_json))
                continue
            except:
                pass

        # 0.5 捕获planning_with_files的init调用，提取phases信息
        # 只在第一次遇到时解析，防止重复
        if not phases_init_parsed and "Planning files initialized" in ln:
            in_planning_output = True
            planning_output_buffer = [ln]
            # 注意：不能在这里调用 logger，否则会造成死锁
            # logger.info("[PHASES DEBUG] 开始捕获 planning 输出")
            # 设置一个延迟，确保所有phase日志都输出完毕
            # 不立即continue，继续累积
            continue

        # 如果在累积planning输出，继续添加
        if in_planning_output:
            planning_output_buffer.append(ln)
            # 注意：不能在这里调用 logger，否则会造成死锁
            # logger.info(f"[PHASES DEBUG] 累积行 {len(planning_output_buffer)}: {ln[:100]}")

            # 检查是否到达输出结尾的多个条件：
            # 1. 包含"Files created"字符串（最可靠的结束标记）
            # 2. 包含返回结果的emoji（✅）
            # 3. 累积超过30行（防止无限等待）
            # 4. 遇到非planning相关的日志（如"Activating tool"等）
            has_total_phases = any("Total Phases:" in l for l in planning_output_buffer)
            # 计算实际phase数量
            phase_count = sum(
                1
                for l in planning_output_buffer
                if re.search(r"^Phase\s+\d+:", l, re.IGNORECASE)
            )

            # 尝试从"Total Phases: X"中提取总数量
            expected_phases = 5  # 默认值
            for l in planning_output_buffer:
                m = re.search(r"Total Phases:\s*(\d+)", l)
                if m:
                    expected_phases = int(m.group(1))
                    break

            is_end_marker = (
                "Files created" in ln
                or "✅ Planning files initialized" in ln
                or "✅ Planning files initialized!" in ln
                or "Planning phases output complete" in ln
            )
            is_non_planning = any(
                keyword in ln
                for keyword in [
                    "Activating tool",
                    "Tool '",
                    "Executing step",
                    "Manus's thoughts",
                ]
            )

            # 修改触发条件：
            # 1. 遇到结束标记（最可靠）
            # 2. 或者累积了预期数量的phase行（确保所有phases都被捕获）
            # 3. 或者超过30行（防止无限等待）
            # 4. 或者遇到非planning日志且有至少预期数量80%的phase（防止过早结束）
            should_parse = (
                is_end_marker
                or (phase_count >= expected_phases)
                or (len(planning_output_buffer) > 30)
                or (is_non_planning and phase_count >= max(3, expected_phases * 0.8))
            )

            # 注意：不能在这里调用 logger，否则会造成死锁
            # logger.info(f"[PHASES CHECK] expected={expected_phases}, phase_count={phase_count}, buffer_len={len(planning_output_buffer)}, end_marker={is_end_marker}, non_planning={is_non_planning}, should_parse={should_parse}")

            if should_parse:
                # 解析累积的输出以提取phases
                phases_text = "\n".join(planning_output_buffer)
                phases = _extract_phases_from_plan(phases_text)
                if phases:
                    phases_init_event = {"type": "phases_init", "phases": phases}
                    events.append(phases_init_event)
                    phases_init_parsed = True  # 标记已解析，防止重复
                    # 注意：不能在这里调用 logger，否则会造成死锁
                    # logger.info(f"[PHASES INIT] Created phases_init event with {len(phases)} phases")
                    # for p in phases:
                    #     logger.info(f"[PHASES INIT]   - Phase {p['num']}: '{p['title']}'")
                else:
                    # 注意：不能在这里调用 logger，否则会造成死锁
                    # logger.warning("[PHASES INIT] No phases extracted from planning output")
                    pass
                in_planning_output = False
                planning_output_buffer = []
                # 如果当前行不是planning相关，需要继续处理
                if not is_end_marker:
                    # 不要continue，让当前行继续被后续逻辑处理
                    pass
                else:
                    continue

        # 0.6 捕获phase更新事件（complete_phase, update_status等）
        m_phase_complete = re.search(r"Phase (\d+) marked as COMPLETE", ln)
        if m_phase_complete:
            phase_num = int(m_phase_complete.group(1))
            events.append(
                {"type": "phase_update", "phase": phase_num, "status": "completed"}
            )
            continue
        m_phase_running = re.search(r"Status updated: Now in Phase (\d+)", ln)
        if m_phase_running:
            phase_num = int(m_phase_running.group(1))
            events.append(
                {"type": "phase_update", "phase": phase_num, "status": "running"}
            )
            continue

        # 0.7 捕获step完成事件
        m_step_complete = re.search(r"Step (\d+) marked as COMPLETE", ln)
        if m_step_complete:
            step_num = int(m_step_complete.group(1))
            events.append({"type": "step_complete", "step": step_num})
            continue

        # 1. 捕捉执行步骤
        m_step = re.search(r"Executing step (\d+)/(\d+)", ln)
        if m_step:
            events.append(
                {
                    "type": "step",
                    "current": int(m_step.group(1)),
                    "total": int(m_step.group(2)),
                }
            )
            continue

        # 2. 捕捉工具调用
        m1 = re.search(r"Activating tool:\s*'([^']+)'", ln)
        if m1:
            tool_name = m1.group(1)
            events.append(
                {
                    "type": "activate",
                    "tool": tool_name,
                    "status": "running",
                    "timestamp": int(time.time() * 1000),
                }
            )
            continue

        # 2.1 捕捉工具执行完成
        m_done = re.search(
            r"Tool '([^']+)' (completed|finished|succeeded|done)", ln, re.I
        )
        if m_done:
            # 查找最近一个activate事件并标记为完成
            tool_name = m_done.group(1)
            for ev in reversed(events):
                if (
                    ev.get("type") == "activate"
                    and ev.get("tool") == tool_name
                    and ev.get("status") == "running"
                ):
                    ev["status"] = "completed"
                    break
            continue

        # 2.2 捕捉工具错误
        m_error = re.search(
            r"Tool '([^']+)' (failed|error|encountered an error)", ln, re.I
        )
        if m_error:
            tool_name = m_error.group(1)
            for ev in reversed(events):
                if (
                    ev.get("type") == "activate"
                    and ev.get("tool") == tool_name
                    and ev.get("status") == "running"
                ):
                    ev["status"] = "error"
                    break
            continue

        # 3. 捕捉思考过程（支持带emoji和不带emoji两种格式）
        m4 = re.search(r"Manus's thoughts:\s*(.*)$", ln, re.DOTALL)
        if m4:
            content = m4.group(1).strip()
            # is_initial: 在第一个 "Executing step" 之前的思考
            is_initial = "Executing step" not in full_context

            # Ensure thought events have a summary and initial flag
            summary = content.split("\n")[0].replace("#", "").replace("*", "").strip()
            if not summary:
                summary = "Thinking..."
            if len(summary) > 80:
                summary = summary[:77] + "..."
            events.append(
                {
                    "type": "thought",
                    "content": content,
                    "summary": summary,
                    "initial": is_initial,
                }
            )
            continue

    return events


def _extract_phases_from_plan(plan_text: str) -> list[dict]:
    """从planning_with_files的输出中提取phases信息"""
    phases = []

    # 注意：不能在日志处理函数中调用 logger，否则会造成死锁
    # logger.info(f"[PHASES EXTRACT] Starting extraction from plan_text length: {len(plan_text)}")
    # logger.info(f"[PHASES EXTRACT] First 500 chars:\n{plan_text[:500]}")

    # 查找所有Phase行（支持带或不带 ### 前缀）
    # 匹配格式：
    # 1. "Phase 1: 标题" (logger.info 输出的格式)
    # 2. "### Phase 1: 标题" (Markdown 格式)
    phase_pattern = re.compile(
        r"(?:###\s*)?Phase\s+(\d+):\s*(.+?)(?=\n|$)", re.IGNORECASE
    )
    matches = phase_pattern.findall(plan_text)

    # logger.info(f"[PHASES EXTRACT] Found {len(matches)} phase matches")

    for phase_num, phase_title in matches:
        # logger.info(f"[PHASES EXTRACT] Phase {phase_num}: title='{phase_title.strip()}'")

        # 提取该phase的steps（如果有的话）
        phase_section = re.search(
            rf"(?:###\s*)?Phase\s+{phase_num}:.*?(?=(?:###\s*)?Phase\s+\d+:|\Z)",
            plan_text,
            re.DOTALL | re.IGNORECASE,
        )

        steps = []
        if phase_section:
            section_text = phase_section.group(0)
            # 提取所有step行
            step_matches = re.findall(r"- \[([ x])\]\s*(.+)", section_text)
            for i, (status, step_text) in enumerate(step_matches, 1):
                steps.append(
                    {"num": i, "text": step_text.strip(), "completed": status == "x"}
                )

        phase_data = {
            "num": int(phase_num),
            "title": phase_title.strip(),
            "status": "pending",  # pending, in_progress, completed
            "steps": steps,
        }
        phases.append(phase_data)
        # logger.info(f"[PHASES EXTRACT] Added phase: num={phase_data['num']}, title='{phase_data['title']}'")

    # logger.info(f"[PHASES EXTRACT] Returning {len(phases)} phases")
    return phases


@app.get("/fs/list")
async def fs_list(sid: str = ""):
    root = str(app_config.workspace_root)
    files = []
    if not os.path.exists(root):
        return {"files": []}

    # 架构改进方案：
    # 1. 如果目录下存在以 sid 命名的文件夹，则只返回该文件夹内的文件。
    # 2. 如果不存在（旧版 Agent），则返回根目录下所有非隐藏文件。
    session_dir = os.path.join(root, sid) if sid and sid != "undefined" else None

    if session_dir and os.path.exists(session_dir):
        # 专门为该 session 服务的子目录
        for r, d, filenames in os.walk(session_dir):
            for f in filenames:
                if f.startswith("."):
                    continue
                abs_p = os.path.join(r, f)
                rel_p = os.path.relpath(abs_p, root)
                files.append(rel_p)
    else:
        # 兜底方案：返回根目录下的文件，但在前端会结合日志进一步过滤
        for f in os.listdir(root):
            abs_p = os.path.join(root, f)
            if os.path.isfile(abs_p) and not f.startswith("."):
                files.append(f)

    return {"files": files}


def _safe_path(p: str, sid: str = "") -> str | None:
    root = os.path.abspath(str(app_config.workspace_root))
    # 彻底清理路径，只保留文件名或相对于 workspace 的路径
    p_str = str(p)
    # 如果是绝对路径且包含 workspace，提取之后的部分
    if root in os.path.abspath(p_str):
        clean_p = os.path.abspath(p_str).split(root)[-1].strip(os.sep).strip("/")
    else:
        # 如果是相对路径，移除可能的 workspace 前缀
        clean_p = p_str.replace("workspace", "").strip("/").strip("\\").strip(os.sep)

    # 尝试直接拼接
    target = os.path.abspath(os.path.join(root, clean_p))
    if target.startswith(root) and os.path.exists(target):
        return target

    # 如果带 sid，尝试在 sid 目录下查找
    if sid and sid != "undefined":
        target_sid = os.path.abspath(os.path.join(root, sid, clean_p))
        if target_sid.startswith(root) and os.path.exists(target_sid):
            return target_sid

    return None


@app.get("/fs/view")
async def fs_view(path: str, sid: str = ""):
    sp = _safe_path(path, sid)
    if not sp:
        return {"error": "not found", "content": ""}
    try:
        with open(sp, "r", encoding="utf-8") as f:
            return {"path": path, "content": f.read()}
    except:
        return {"error": "read failed", "content": ""}


@app.get("/manus/run_sse")
async def manus_run_sse(prompt: str, sid: str = "default", mode: str = "direct"):
    queue: asyncio.Queue = asyncio.Queue()
    done = asyncio.Event()
    # 用于累积planning_with_files的多行日志
    log_buffer = []
    # 用于追踪已发送的事件，避免重复
    sent_event_ids = set()
    last_activity = time.time()

    # 后端驱动的phase状态管理
    all_phases = []  # 保存所有提取的phases
    current_phase_index = 0  # 当前活跃的phase索引
    phases_initialized = False  # 是否已初始化phases
    sent_phase_indices = set()  # 已发送给前端的phase索引

    queue.put_nowait({"type": "status", "value": "starting"})

    def sink(m):
        nonlocal log_buffer, all_phases, current_phase_index, phases_initialized, sent_phase_indices, last_activity
        last_activity = time.time()
        text = str(m)
        queue.put_nowait({"type": "log", "text": text})

        # 累积日志行以便解析多行事件
        log_buffer.append(text)
        # 只处理最近的日志，避免buffer过大
        if len(log_buffer) > 100:
            log_buffer = log_buffer[-50:]

        # 解析事件（传入累积的日志）
        for ev in _parse_tool_events(log_buffer):
            # 后端驱动的phase管理
            if ev.get("type") == "phases_init" and ev.get("phases"):
                # 第一次提取到phases，保存到后端状态
                if not phases_initialized:
                    all_phases = ev["phases"]
                    phases_initialized = True
                    # 注意：不能在 sink 中调用 logger，否则会造成死锁
                    # logger.info(f"[BACKEND PHASE] Initialized with {len(all_phases)} phases")
                    # logger.info(f"[BACKEND PHASE] Phase titles: {[p['title'] for p in all_phases]}")

                    # ✅ 逐步展开：只发送第一个phase给前端（状态设为running）
                    if len(all_phases) > 0:
                        first_phase = all_phases[0].copy()
                        first_phase["status"] = "running"
                        ev["phases"] = [first_phase]
                        sent_phase_indices.add(0)
                        # logger.info(f"[BACKEND PHASE] Sending first phase: {first_phase['num']} - {first_phase['title']}")
                    else:
                        ev["phases"] = []
                else:
                    # 已经初始化过，跳过重复的phases_init
                    # logger.info(f"[BACKEND PHASE] Skipping duplicate phases_init event (already initialized with {len(all_phases)} phases)")
                    continue  # 关键：continue会阻止这个事件被发送到line 458

            elif ev.get("type") == "phase_update":
                phase_num = ev.get("phase")
                status = ev.get("status")

                # 找到对应的phase索引
                phase_idx = next(
                    (i for i, p in enumerate(all_phases) if p["num"] == phase_num), None
                )

                if phase_idx is not None:
                    # 注意：不能在 sink 中调用 logger，否则会造成死锁
                    # logger.info(f"[BACKEND PHASE] Phase {phase_num} status update: {status}")

                    if status == "completed":
                        # 标记当前phase为完成
                        all_phases[phase_idx]["status"] = "completed"

                        # 发送当前phase的完成更新
                        ev["phase_data"] = all_phases[phase_idx]

                        # ✅ 逐步展开：如果有下一个phase，发送新的phase事件
                        next_idx = phase_idx + 1
                        if (
                            next_idx < len(all_phases)
                            and next_idx not in sent_phase_indices
                        ):
                            next_phase = all_phases[next_idx].copy()
                            next_phase["status"] = "running"
                            sent_phase_indices.add(next_idx)

                            # 发送下一个phase的初始化事件
                            queue.put_nowait(
                                {
                                    "type": "tool_event",
                                    "payload": {
                                        "type": "phase_next",
                                        "phase": next_phase,
                                    },
                                }
                            )
                            # 注意：不能在 sink 中调用 logger，否则会造成死锁
                            # logger.info(f"[BACKEND PHASE] Auto-sending next phase: {next_phase['num']} - {next_phase['title']}")
                    else:
                        # 其他状态更新（running等）
                        all_phases[phase_idx]["status"] = status
                        ev["phase_data"] = all_phases[phase_idx]

            # 为事件生成唯一ID，用于去重
            event_id = None
            if ev.get("type") == "phases_init":
                # phases_init 事件只应该发送一次
                event_id = f"phases_init_{len(ev.get('phases', []))}"
            elif ev.get("type") == "phase_update":
                event_id = f"phase_update_{ev.get('phase')}_{ev.get('status')}"
            elif ev.get("type") == "phase_next":
                # phase_next 事件唯一ID
                event_id = f"phase_next_{ev.get('phase', {}).get('num')}"
            elif ev.get("type") == "step_complete":
                event_id = f"step_complete_{ev.get('step')}"
            elif ev.get("type") == "activate":
                # activate 事件：每个工具调用应该唯一
                event_id = f"activate_{ev.get('tool')}_{ev.get('timestamp', int(time.time()*1000))}"
            elif ev.get("type") == "thought":
                # thought 事件：基于内容生成hash去重
                import hashlib

                content = ev.get("content", "")
                if content:
                    content_hash = hashlib.md5(content.encode("utf-8")).hexdigest()[:16]
                    event_id = f"thought_{content_hash}"

            # 如果事件有ID且已经发送过，跳过
            if event_id and event_id in sent_event_ids:
                continue

            # 发送事件并记录
            queue.put_nowait({"type": "tool_event", "payload": ev})
            if event_id:
                sent_event_ids.add(event_id)

    sink_id = logger.add(sink, level="INFO")

    # Start file monitor for real-time writing visualization
    monitor = FileMonitor(queue, sid, str(app_config.workspace_root))
    monitor.start()

    # 根据模式调整prompt
    # 'planning' 和 'build' 都使用 planning 模式（构建项目需要规划）
    if mode in ["planning", "build"]:
        # 在planning模式下，添加明确的指令要求agent使用planning_with_files工具
        enhanced_prompt = f"""请先使用 planning_with_files 工具制定详细的执行计划，然后逐步执行。

用户需求: {prompt}

注意：
1. 必须先调用 planning_with_files 工具来生成执行计划
2. 计划应包含详细的步骤和每个步骤的预期结果
3. 执行过程中应严格按照计划进行
4. 如有需要，可以调整计划

**重要输出要求**：
- 在执行过程中，请专注于工具调用和任务实现，不要输出详细的执行步骤说明
- 只在任务完成后输出最终回复，必须是对“当前任务”的整体归纳与交付说明，不要包含过程性思考
- 最终回复格式必须包含：
  1. 完成情况（1-2句话）
  2. 核心功能与亮点（分点）
  3. 交付文件说明（分点）
- 最终回复语气应类似：
  “恭喜！项目已成功创建并构建完毕。该平台旨在……核心功能包括：……交付文件说明：……”"""
        logger.info(f"[MODE] Planning mode enabled")
    else:
        # 直接执行模式，添加输出要求
        enhanced_prompt = f"""{prompt}

**重要输出要求**：
- 在执行过程中，请专注于工具调用和任务实现，不要输出详细的执行步骤说明
- 只在任务完成后输出最终回复，必须是对“当前任务”的整体归纳与交付说明，不要包含过程性思考
- 最终回复格式必须包含：
  1. 完成情况（1-2句话）
  2. 核心功能与亮点（分点）
  3. 交付文件说明（分点）
- 最终回复语气应类似：
  “恭喜！项目已成功创建并构建完毕。该平台旨在……核心功能包括：……交付文件说明：……”"""
        logger.info(f"[MODE] Direct execution mode")

    async def runner():
        nonlocal last_activity
        had_error = False
        agent = None
        try:
            agent = await PlanningManusV2Direct.create()
            # 架构改进：为 Agent 设置专属会话目录，实现物理隔离
            if hasattr(agent, "set_session_id"):
                agent.set_session_id(sid)

            # 在 planning 模式下，强制初始化 planning
            if mode == "planning":
                logger.info(f"[MODE] Forcing planning initialization")
                # 设置强制规划模式标志
                agent._force_planning_mode = True  # 新增：强制规划模式
                agent._planning_initialized = False  # 确保未初始化
                # 增加复杂度分数，确保触发自动初始化
                agent.COMPLEXITY_THRESHOLD = 0  # 降低阈值，确保任何任务都被视为复杂

            current_response = ""

            def on_token(token: str):
                nonlocal current_response, last_activity
                current_response += token
                last_activity = time.time()
                logger.info(f"[TOKEN] Sending token: {token[:50]}...")  # 调试日志
                queue.put_nowait({"type": "answer_chunk", "text": token})

            logger.info(
                f"[RUNNER] Starting agent run with prompt: {enhanced_prompt[:100]}..."
            )  # 调试日志
            max_runtime = int(os.getenv("MANUS_RUN_TIMEOUT", "900"))
            idle_timeout = int(os.getenv("MANUS_IDLE_TIMEOUT", "120"))
            run_task = asyncio.create_task(
                agent.run(enhanced_prompt, on_token=on_token)
            )
            # ✅ 修复：首次等待给LLM足够时间返回第一个token
            initial_timeout = 30  # 首次等待30秒

            while True:
                try:
                    await asyncio.wait_for(run_task, timeout=initial_timeout)
                    logger.info(
                        f"[RUNNER] agent.run() completed naturally. "
                        f"task.done()={run_task.done()}, "
                        f"task.cancelled()={run_task.cancelled()}"
                    )
                    break
                except asyncio.TimeoutError:
                    initial_timeout = 1.0  # 后续等待改回1秒
                    idle_time = time.time() - last_activity
                    logger.info(
                        f"[RUNNER] asyncio.wait_for timeout, "
                        f"idle_time={idle_time:.2f}s, "
                        f"task.done()={run_task.done()}, "
                        f"last_activity={last_activity}, current_time={time.time()}"
                    )
                    if idle_time > idle_timeout:
                        run_task.cancel()
                        queue.put_nowait(
                            {
                                "type": "error",
                                "message": "长时间未收到模型响应，已终止本次执行。请检查模型服务或网络状态。",
                            }
                        )
                        had_error = True
                        break
            if not run_task.done():
                try:
                    await run_task
                except asyncio.CancelledError:
                    pass
            else:
                if run_task.cancelled():
                    had_error = True
                elif run_task.exception():
                    raise run_task.exception()
            logger.info(
                f"[RUNNER] Agent run completed. Response length: {len(current_response)}"
            )  # 调试日志
            if not had_error:
                queue.put_nowait({"type": "status", "value": "done"})
        except asyncio.TimeoutError:
            had_error = True
            queue.put_nowait(
                {
                    "type": "error",
                    "message": "运行超时，已停止等待。请检查模型配置或减少任务复杂度。",
                }
            )
        except Exception as e:
            had_error = True
            queue.put_nowait({"type": "error", "message": str(e)})
        finally:
            if agent:
                await agent.cleanup()
            logger.remove(sink_id)
            monitor.stop()
            done.set()

    asyncio.create_task(runner())
    return StreamingResponse(
        _sse_gen(queue, done),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/health")
async def health():
    return {"ok": True}


# ==================== MCP Management API ====================

import json

from app.tool.mcp import MCPClients


def _get_mcp_config_path() -> Path:
    """获取 MCP 配置文件路径"""
    return PROJECT_ROOT / "config" / "mcp.json"


def _load_mcp_config() -> Dict[str, Any]:
    """加载 MCP 配置"""
    config_path = _get_mcp_config_path()
    if not config_path.exists():
        return {"mcpServers": {}}
    try:
        with config_path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Failed to load MCP config: {e}")
        return {"mcpServers": {}}


def _save_mcp_config(config: Dict[str, Any]) -> bool:
    """保存 MCP 配置"""
    config_path = _get_mcp_config_path()
    try:
        with config_path.open("w", encoding="utf-8") as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        logger.error(f"Failed to save MCP config: {e}")
        return False


@app.get("/api/mcp/servers")
async def list_mcp_servers():
    """列出所有配置的 MCP 服务器"""
    try:
        config = _load_mcp_config()
        servers = []

        for server_id, server_config in config.get("mcpServers", {}).items():
            servers.append(
                {
                    "id": server_id,
                    "type": server_config.get("type"),
                    "url": server_config.get("url"),
                    "command": server_config.get("command"),
                    "args": server_config.get("args", []),
                    "description": server_config.get("description", ""),
                    "env": server_config.get("env", {}),
                }
            )

        return {"servers": servers, "total": len(servers)}
    except Exception as e:
        logger.error(f"Error listing MCP servers: {e}")
        return {"error": str(e), "servers": [], "total": 0}


@app.post("/api/mcp/servers")
async def add_mcp_server(request: Request):
    """添加新的 MCP 服务器"""
    try:
        data = await request.json()

        # 验证必需字段
        if "id" not in data or "type" not in data:
            return {"error": "Missing required fields: id, type"}

        server_id = data["id"]
        server_type = data["type"]

        # 验证类型
        if server_type not in ["sse", "stdio"]:
            return {"error": "Invalid type. Must be 'sse' or 'stdio'"}

        # 验证类型特定字段
        if server_type == "sse" and "url" not in data:
            return {"error": "Missing required field 'url' for SSE server"}
        if server_type == "stdio" and "command" not in data:
            return {"error": "Missing required field 'command' for stdio server"}

        # 加载现有配置
        config = _load_mcp_config()

        # 检查是否已存在
        if server_id in config.get("mcpServers", {}):
            return {"error": f"Server '{server_id}' already exists"}

        # 添加服务器
        if "mcpServers" not in config:
            config["mcpServers"] = {}

        config["mcpServers"][server_id] = {
            "type": server_type,
            "url": data.get("url"),
            "command": data.get("command"),
            "args": data.get("args", []),
            "description": data.get("description", ""),
        }

        # 添加环境变量（如果有）
        if "env" in data:
            config["mcpServers"][server_id]["env"] = data["env"]

        # 保存配置
        if _save_mcp_config(config):
            logger.info(f"Added MCP server: {server_id}")
            return {"success": True, "server_id": server_id}
        else:
            return {"error": "Failed to save configuration"}

    except Exception as e:
        logger.error(f"Error adding MCP server: {e}")
        return {"error": str(e)}


@app.delete("/api/mcp/servers/{server_id}")
async def delete_mcp_server(server_id: str):
    """删除 MCP 服务器"""
    try:
        config = _load_mcp_config()

        if server_id not in config.get("mcpServers", {}):
            return {"error": f"Server '{server_id}' not found"}

        # 删除服务器
        del config["mcpServers"][server_id]

        # 保存配置
        if _save_mcp_config(config):
            logger.info(f"Deleted MCP server: {server_id}")
            return {"success": True, "server_id": server_id}
        else:
            return {"error": "Failed to save configuration"}

    except Exception as e:
        logger.error(f"Error deleting MCP server: {e}")
        return {"error": str(e)}


@app.post("/api/mcp/servers/{server_id}/test")
async def test_mcp_server(server_id: str, request: Request):
    """测试 MCP 服务器连接"""
    try:
        config = _load_mcp_config()
        servers = config.get("mcpServers", {})

        if server_id not in servers:
            return {"error": f"Server '{server_id}' not found"}

        server_config = servers[server_id]

        # 创建 MCP 客户端并测试连接
        mcp_client = MCPClients()

        try:
            if server_config["type"] == "sse":
                await mcp_client.connect_sse(
                    server_url=server_config["url"], server_id=server_id
                )
            else:  # stdio
                await mcp_client.connect_stdio(
                    command=server_config["command"],
                    args=server_config.get("args", []),
                    server_id=server_id,
                )

            # 获取可用工具
            tools_result = await mcp_client.list_tools()
            tools = [
                {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.inputSchema,
                }
                for tool in tools_result.tools
            ]

            # 断开连接
            await mcp_client.disconnect(server_id)

            return {
                "success": True,
                "server_id": server_id,
                "tools": tools,
                "total_tools": len(tools),
            }

        except Exception as e:
            return {"success": False, "server_id": server_id, "error": str(e)}

    except Exception as e:
        logger.error(f"Error testing MCP server: {e}")
        return {"error": str(e)}


@app.get("/api/mcp/servers/{server_id}/tools")
async def get_server_tools(server_id: str):
    """获取服务器的可用工具（不测试连接）"""
    try:
        config = _load_mcp_config()
        servers = config.get("mcpServers", {})

        if server_id not in servers:
            return {"error": f"Server '{server_id}' not found"}

        # 返回服务器配置信息
        server_config = servers[server_id]
        return {
            "server_id": server_id,
            "type": server_config["type"],
            "url": server_config.get("url"),
            "command": server_config.get("command"),
            "note": "Connect to test connection and list available tools",
        }

    except Exception as e:
        logger.error(f"Error getting server tools: {e}")
        return {"error": str(e)}


# ==================== LLM Configuration Management API ====================


def _get_llm_config_path() -> Path:
    """获取 LLM 配置文件路径"""
    return PROJECT_ROOT / "config" / "llm.json"


def _load_llm_config() -> Dict[str, Any]:
    """加载 LLM 配置"""
    config_path = _get_llm_config_path()
    if not config_path.exists():
        # 如果配置文件不存在，返回当前默认配置
        return {"models": {}, "default": None}
    try:
        with config_path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Failed to load LLM config: {e}")
        return {"models": {}, "default": None}


def _save_llm_config(config: Dict[str, Any]) -> bool:
    """保存 LLM 配置"""
    config_path = _get_llm_config_path()
    try:
        with config_path.open("w", encoding="utf-8") as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        logger.error(f"Failed to save LLM config: {e}")
        return False


def _get_main_config_path() -> Path:
    return PROJECT_ROOT / "config" / "config.toml"


def _load_main_config_text() -> str:
    return _get_main_config_path().read_text(encoding="utf-8")


def _toml_value(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        items = []
        for item in value:
            v = _toml_value(item)
            if v is not None:
                items.append(v)
        return f"[{', '.join(items)}]"
    return json.dumps(str(value), ensure_ascii=False)


def _build_compaction_toml(compaction: CompactionSettings) -> str:
    data = compaction.model_dump()
    order = [
        "auto",
        "max_input_tokens",
        "output_reserve_tokens",
        "token_threshold_ratio",
        "min_messages_to_compact",
        "retain_last_messages",
        "max_summary_tokens",
        "cooldown_steps",
        "summary_prefix",
        "persist_summary",
        "include_persisted_memory",
        "memory_filename",
        "max_persisted_summaries",
        "retain_system_messages",
        "rule_keywords",
        "include_plan_snapshot",
        "plan_filename",
        "plan_max_chars",
        "max_pinned_messages",
    ]
    lines = ["[compaction]"]
    for key in order:
        value = _toml_value(data.get(key))
        if value is None:
            continue
        lines.append(f"{key} = {value}")
    return "\n".join(lines)


def _build_skills_toml(skills: SkillSettings) -> str:
    data = skills.model_dump()
    order = ["enabled", "directories", "allow", "deny", "ask"]
    lines = ["[skills]"]
    for key in order:
        value = _toml_value(data.get(key))
        if value is None:
            continue
        lines.append(f"{key} = {value}")
    return "\n".join(lines)


def _update_compaction_section(raw_text: str, section_text: str) -> str:
    pattern = re.compile(r"(?ms)^\[compaction\]\s*(?:.*?)(?=^\[|\Z)")
    if pattern.search(raw_text):
        updated = pattern.sub(section_text + "\n\n", raw_text)
        return updated.rstrip() + "\n"
    return raw_text.rstrip() + "\n\n" + section_text + "\n"


def _update_skills_section(raw_text: str, section_text: str) -> str:
    pattern = re.compile(r"(?ms)^\[skills\]\s*(?:.*?)(?=^\[|\Z)")
    if pattern.search(raw_text):
        updated = pattern.sub(section_text + "\n\n", raw_text)
        return updated.rstrip() + "\n"
    return raw_text.rstrip() + "\n\n" + section_text + "\n"


@app.get("/api/llm/models")
async def list_llm_models():
    """列出所有配置的 LLM 模型"""
    try:
        # 从主配置中获取当前配置的模型
        llm_config = config.llm

        models = []
        for model_key, model_settings in llm_config.items():
            models.append(
                {
                    "key": model_key,
                    "model": model_settings.model,
                    "base_url": model_settings.base_url,
                    "max_tokens": model_settings.max_tokens,
                    "temperature": model_settings.temperature,
                    "api_type": model_settings.api_type,
                    "is_default": model_key == "default",
                }
            )

        return {"models": models, "total": len(models)}
    except Exception as e:
        logger.error(f"Error listing LLM models: {e}")
        return {"error": str(e), "models": [], "total": 0}


@app.get("/api/llm/current")
async def get_current_model():
    """获取当前使用的模型"""
    try:
        current_config = config.llm.get(
            "default", config.llm[list(config.llm.keys())[0]]
        )

        return {
            "model": current_config.model,
            "base_url": current_config.base_url,
            "max_tokens": current_config.max_tokens,
            "temperature": current_config.temperature,
            "api_type": current_config.api_type,
        }
    except Exception as e:
        logger.error(f"Error getting current model: {e}")
        return {"error": str(e)}


@app.post("/api/llm/models")
async def add_llm_model(request: Request):
    """添加新的 LLM 模型配置"""
    try:
        data = await request.json()

        # 验证必需字段
        required_fields = ["key", "model", "base_url", "api_key"]
        for field in required_fields:
            if field not in data:
                return {"error": f"Missing required field: {field}"}

        model_key = data["key"]

        # 加载现有配置
        llm_config = _load_llm_config()

        # 检查是否已存在
        if model_key in llm_config.get("models", {}):
            return {"error": f"Model '{model_key}' already exists"}

        # 添加模型
        if "models" not in llm_config:
            llm_config["models"] = {}

        llm_config["models"][model_key] = {
            "model": data["model"],
            "base_url": data["base_url"],
            "api_key": data["api_key"],
            "max_tokens": data.get("max_tokens", 4096),
            "temperature": data.get("temperature", 1.0),
            "api_type": data.get("api_type", "openai"),
            "api_version": data.get("api_version", ""),
        }

        # 保存配置
        if _save_llm_config(llm_config):
            logger.info(f"Added LLM model: {model_key}")
            return {"success": True, "model_key": model_key}
        else:
            return {"error": "Failed to save configuration"}

    except Exception as e:
        logger.error(f"Error adding LLM model: {e}")
        return {"error": str(e)}


@app.delete("/api/llm/models/{model_key}")
async def delete_llm_model(model_key: str):
    """删除 LLM 模型配置"""
    try:
        # 不允许删除默认模型
        if model_key == "default":
            return {"error": "Cannot delete default model"}

        llm_config = _load_llm_config()

        if model_key not in llm_config.get("models", {}):
            return {"error": f"Model '{model_key}' not found"}

        # 删除模型
        del llm_config["models"][model_key]

        # 如果这是默认模型，清除默认设置
        if llm_config.get("default") == model_key:
            llm_config["default"] = None

        # 保存配置
        if _save_llm_config(llm_config):
            logger.info(f"Deleted LLM model: {model_key}")
            return {"success": True, "model_key": model_key}
        else:
            return {"error": "Failed to save configuration"}

    except Exception as e:
        logger.error(f"Error deleting LLM model: {e}")
        return {"error": str(e)}


@app.post("/api/llm/models/{model_key}/set-default")
async def set_default_model(model_key: str):
    """设置默认模型"""
    try:
        llm_config = _load_llm_config()

        if model_key not in llm_config.get("models", {}):
            return {"error": f"Model '{model_key}' not found"}

        llm_config["default"] = model_key

        # 保存配置
        if _save_llm_config(llm_config):
            logger.info(f"Set default model: {model_key}")
            return {"success": True, "model_key": model_key}
        else:
            return {"error": "Failed to save configuration"}

    except Exception as e:
        logger.error(f"Error setting default model: {e}")
        return {"error": str(e)}


@app.get("/api/memory/config")
async def get_memory_config():
    try:
        compaction = config.compaction
        return {"config": compaction.model_dump()}
    except Exception as e:
        logger.error(f"Error getting memory config: {e}")
        return {"error": str(e), "config": {}}


@app.post("/api/memory/config")
async def update_memory_config(request: Request):
    try:
        data = await request.json()
        compaction = CompactionSettings(**data)
        raw_text = _load_main_config_text()
        section_text = _build_compaction_toml(compaction)
        updated_text = _update_compaction_section(raw_text, section_text)
        _get_main_config_path().write_text(updated_text, encoding="utf-8")
        config._config.compaction = compaction
        return {"success": True, "config": compaction.model_dump()}
    except Exception as e:
        logger.error(f"Error updating memory config: {e}")
        return {"error": str(e)}


@app.get("/api/skills/config")
async def get_skills_config():
    try:
        skills_config = config.skills_config
        return {"config": skills_config.model_dump() if skills_config else {}}
    except Exception as e:
        logger.error(f"Error getting skills config: {e}")
        return {"error": str(e), "config": {}}


@app.post("/api/skills/config")
async def update_skills_config(request: Request):
    try:
        data = await request.json()
        skills = SkillSettings(**data)
        raw_text = _load_main_config_text()
        section_text = _build_skills_toml(skills)
        updated_text = _update_skills_section(raw_text, section_text)
        _get_main_config_path().write_text(updated_text, encoding="utf-8")
        config._config.skills_config = skills
        return {"success": True, "config": skills.model_dump()}
    except Exception as e:
        logger.error(f"Error updating skills config: {e}")
        return {"error": str(e)}


# ==================== Authentication API ====================


@app.post("/api/auth/send-code")
async def auth_send_code(request: Request):
    """发送验证码"""
    from app.auth.routes import api_send_code

    data = await request.json()
    return await api_send_code(data)


@app.post("/api/auth/register")
async def auth_register(request: Request):
    """用户注册"""
    from app.auth.routes import api_register

    data = await request.json()
    return await api_register(data)


@app.post("/api/auth/login")
async def auth_login(request: Request, response: Response):
    """用户登录"""
    from app.auth.routes import api_login

    data = await request.json()
    return await api_login(data, response)


@app.post("/api/auth/logout")
async def auth_logout(request: Request, response: Response):
    """用户登出"""
    from app.auth.routes import api_logout

    data = (
        await request.json()
        if request.headers.get("content-type") == "application/json"
        else {}
    )
    return await api_logout(data, response)


@app.get("/api/auth/me")
async def auth_get_current_user(request: Request):
    """获取当前用户信息"""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        return {"error": "未提供 token"}

    from app.auth.routes import api_get_current_user

    return await api_get_current_user(token)


@app.post("/api/auth/update-profile")
async def auth_update_profile(request: Request):
    """更新用户资料"""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        return {"error": "未登录"}

    data = await request.json()

    from app.auth.routes import api_update_profile

    return await api_update_profile(data, token)


@app.post("/api/auth/change-password")
async def auth_change_password(request: Request):
    """修改密码"""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        return {"error": "未登录"}

    data = await request.json()

    from app.auth.routes import api_change_password

    return await api_change_password(data, token)
