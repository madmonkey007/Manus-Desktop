# OpenManus 任务执行逻辑完整梳理

## 📋 目录
1. [系统架构](#系统架构)
2. [执行流程](#执行流程)
3. [模式对比](#模式对比)
4. [事件流](#事件流)
5. [关键组件](#关键组件)

---

## 🏗️ 系统架构

### 核心组件

```
┌─────────────────────────────────────────────────┐
│              前端 (manus.html/manus.js)          │
├─────────────────────────────────────────────────┤
│  • 用户输入 (prompt + mode)                      │
│  • 事件接收 (EventSource/SSE)                   │
│  • 事件去重和渲染                                 │
│  • 文件监控可视化                                 │
└────────────────┬────────────────────────────────┘
                 │ SSE (HTTP Streaming)
                 ↓
┌─────────────────────────────────────────────────┐
│              后端 (proxy.py)                     │
├─────────────────────────────────────────────────┤
│  • 路由处理 (/manus/run_sse)                     │
│  • 模式增强 (planning/direct)                    │
│  • 日志解析 (_parse_tool_events)                 │
│  • 事件去重 (sent_event_ids)                     │
│  • 文件监控 (FileMonitor)                         │
└────────────────┬────────────────────────────────┘
                 │
                 ↓
┌─────────────────────────────────────────────────┐
│           Agent (PlanningManus)                   │
├─────────────────────────────────────────────────┤
│  • 规划初始化 (planning_with_files)               │
│  • 工具调用管理 (toolcall)                        │
│  • 步骤追踪 (step tracking)                       │
│  • 数据卸载 (findings.md)                         │
└────────────────┬────────────────────────────────┘
                 │
        ┌────────┴────────┐
        ↓                 ↓
┌──────────────┐  ┌──────────────┐
│  LLM API     │  │   文件系统    │
│  (DeepSeek)  │  │  (workspace) │
└──────────────┘  └──────────────┘
```

---

## 🔄 执行流程

### 1. 用户提交任务

**前端输入：**
```javascript
// manus.js (第620-644行)
const backendMode = state.agentMode === 'planning' ? 'planning' : 'direct';
const es = new EventSource(
    `/manus/run_sse?prompt=${encodeURIComponent(p)}&sid=${state.activeId}&mode=${backendMode}`
);
```

**后端接收：**
```python
# proxy.py (第304-305行)
@app.get("/manus/run_sse")
async def manus_run_sse(prompt: str, sid: str = "default", mode: str = "direct"):
```

### 2. 模式增强与提示词构建

#### 规划模式 (mode="planning")
```python
# proxy.py (第351-369行)
enhanced_prompt = f"""请先使用 planning_with_files 工具制定详细的执行计划，然后逐步执行。

用户需求: {prompt}

注意：
1. 必须先调用 planning_with_files 工具来生成执行计划
2. 计划应包含详细的步骤和每个步骤的预期结果
3. 执行过程中应严格按照计划进行
4. 如有需要，可以调整计划

**重要输出要求**：
- 在执行过程中，请专注于工具调用和任务实现，不要输出详细的执行步骤说明
- 只在任务完成后，输出一份简洁的项目总结，包含：
  1. 项目完成情况说明（1-2句话）
  2. 交付内容概览（核心功能和特点）
  3. 生成的文件列表"""
```

#### 直接执行模式 (mode="direct")
```python
# proxy.py (第371-380行)
enhanced_prompt = f"""{prompt}

**重要输出要求**：
- 在执行过程中，请专注于工具调用和任务实现，不要输出详细的执行步骤说明
- 只在任务完成后，输出一份简洁的项目总结，包含：
  1. 项目完成情况说明（1-2句话）
  2. 交付内容概览（核心功能和特点）
  3. 生成的文件列表"""
```

### 3. Agent 执行逻辑

#### 3.1 规划初始化

```python
# planning_manus.py (第47-48行)
if not self._planning_initialized:
    await self._auto_init_planning()
```

**自动初始化规划：**
```python
# planning_manus.py (第64-95行)
async def _auto_init_planning(self):
    """自动初始化规划"""
    # 1. 检查强制规划模式标志
    if self._force_planning_mode:
        logger.info("🎯 FORCED PLANNING MODE: Initializing planning-with-files...")
        await self._execute_planning_init()
        return

    # 2. 分析任务复杂度
    complexity_score = sum(1 for indicator in complexity_indicators if indicator in messages_text)

    # 3. 如果任务复杂（>3步），自动初始化
    if complexity_score >= self.COMPLEXITY_THRESHOLD:
        logger.info(f"🎯 COMPLEX TASK DETECTED (score: {complexity_score})")
        await self._execute_planning_init()
```

**调用 planning_with_files 工具：**
```python
# planning_manus.py (第97-159行)
async def _execute_planning_init(self):
    # 1. 提取用户需求
    user_messages = [m for m in self.messages if m.role == "user"]
    raw_content = user_messages[0].content

    # 2. 从增强提示词中提取真实需求
    if "用户需求:" in raw_content:
        goal = re.search(r'用户需求:\s*(.+?)(?:\n\n注意：|\n\n\*\*|$)', raw_content).group(1).strip()

    # 3. 提供默认阶段
    default_phases = [
        "项目规划与需求分析",
        "核心功能实现",
        "界面设计与美化",
        "功能测试与验证",
        "文档与总结"
    ]

    # 4. 调用 planning_with_files init 命令
    result = await tool.execute(
        command="init",
        goal=goal,
        phases=default_phases
    )
```

#### 3.2 工具调用流程

```python
# planning_manus.py (第41-100行)
async def think(self, on_token=None):
    """每次工具调用前都会执行"""

    # 1. 检查是否需要初始化规划
    if not self._planning_initialized:
        await self._auto_init_planning()

    # 2. 每3步强制读取计划（保持上下文）
    if self._steps_since_last_offload >= 3:
        logger.info("⏰ TIME TO REFRESH: Reading task_plan.md")
        await self._force_read_plan()
        self._steps_since_last_offload = 0

    # 3. 如果有大量发现，提示卸载到 findings.md
    if self._steps_since_last_offload >= 3:
        logger.warning("💾 OFFLOAD NEEDED: Consider saving discoveries to findings.md")

    # 4. 调用父类的 think 方法
    return await super().think(on_token=on_token)
```

#### 3.3 数据卸载机制

```python
# planning_manus.py (第175-180行)
async def _force_read_plan(self):
    """强制读取计划文件"""
    from app.tool.planning_with_files import PlanningWithFilesTool

    tool = PlanningWithFilesTool()
    result = await tool.execute(command="read_plan")

    # 将计划内容注入到消息中
    plan_message = Message.system_message(f"📋 **当前任务计划**\n\n{result.output}")
    self.messages.append(plan_message)
```

### 4. 事件流处理

#### 4.1 日志收集

```python
# proxy.py (第313-344行)
def sink(m):
    """每次后端产生日志时调用"""
    text = str(m)

    # 1. 发送日志到前端
    queue.put_nowait({"type": "log", "text": text})

    # 2. 累积日志行（用于解析多行事件）
    log_buffer.append(text)
    if len(log_buffer) > 100:
        log_buffer = log_buffer[-50:]

    # 3. 解析事件（传入累积的日志）
    for ev in _parse_tool_events(log_buffer):
        # 4. 生成唯一ID，避免重复
        event_id = f"{ev['type']}_{ev.get('phase', '')}_{ev.get('status', '')}"

        # 5. 去重检查
        if event_id in sent_event_ids:
            continue

        # 6. 发送事件并记录
        queue.put_nowait({"type": "tool_event", "payload": ev})
        sent_event_ids.add(event_id)
```

#### 4.2 事件解析

```python
# proxy.py (第69-190行)
def _parse_tool_events(logs: list[str]) -> list[dict]:
    """解析日志并提取结构化事件"""
    events = []
    full_context = "".join(logs)

    for ln in logs:
        # 1. 捕获文件事件（优先级最高）
        if "[FILE_EVENT_BUS]" in ln:
            raw_json = ln.split("[FILE_EVENT_BUS]")[1].strip()
            events.append(json.loads(raw_json))
            continue

        # 2. 捕获 planning_with_files 的 init 调用
        if "Planning files initialized" in ln or "Task Plan:" in ln:
            in_planning_output = True
            planning_output_buffer = [ln]
            continue

        # 3. 累积 planning 输出
        if in_planning_output:
            planning_output_buffer.append(ln)
            if "Files created" in ln or len(planning_output_buffer) > 20:
                phases_text = "\n".join(planning_output_buffer)
                phases = _extract_phases_from_plan(phases_text)
                if phases:
                    events.append({"type": "phases_init", "phases": phases})
                    logger.info(f"[PHASES] Captured {len(phases)} phases")
                in_planning_output = False
                continue

        # 4. 捕获阶段更新事件
        m_phase = re.search(r"Phase (\d+) marked as COMPLETE", ln)
        if m_phase:
            events.append({"type": "phase_update", "phase": int(m_phase.group(1)), "status": "completed"})

        # 5. 捕获步骤完成事件
        m_step = re.search(r"Step (\d+) marked as COMPLETE", ln)
        if m_step:
            events.append({"type": "step_complete", "step": int(m_step.group(1))})

    return events
```

### 5. 前端事件处理

#### 5.1 事件接收

```javascript
// manus.js (第622-644行)
es.onmessage = (e) => {
    try {
        const data = JSON.parse(e.data);

        // 1. 处理工具事件
        if (data.type === 'tool_event') {
            const eventData = data.data || data.payload;
            if (eventData) {
                // 过滤空内容的 thought
                if (eventData.type === 'thought' &&
                    (!eventData.content || eventData.content.trim() === '')) {
                    return; // 跳过空 thought
                }

                // 去重检查
                const isDuplicate = s.toolEvents.some(ev =>
                    ev.type === eventData.type &&
                    ev.content === eventData.content &&
                    ev.timestamp === eventData.timestamp
                );

                if (!isDuplicate) {
                    s.toolEvents.push(eventData);
                }
            }
        }

        // 2. 处理文件操作
        else if (data.type === 'file_operation_start') { ... }
        else if (data.type === 'file_content_chunk') { ... }
        else if (data.type === 'file_operation_complete') { ... }

        // 3. 渲染更新
        state.renderThrottle = requestAnimationFrame(() => {
            renderResults();
            save();
        });
    } catch(err) {
        console.error("Parse error:", err);
    }
};
```

#### 5.2 阶段渲染

```javascript
// manus.js (第463-495行)
if (phases && phases.length > 0) {
    // 有 phases - 按阶段渲染
    phases.forEach((phase, idx) => {
        const phaseNum = phase.num || phase.number || idx + 1;
        const phaseName = simplifyPhaseTitle(phase.title || phase.text || phase);

        // 找到这个阶段的事件
        let phaseEvents = [];

        if (phase.number && phase.startIndex !== undefined) {
            // 使用前端提取的阶段信息
            const nextPhase = phases[idx + 1];
            const endIdx = nextPhase ? nextPhase.startIndex : s.toolEvents.length;
            phaseEvents = s.toolEvents.slice(phase.startIndex, endIdx)
                .filter(ev => ev.type === 'thought' || ev.type === 'activate');
        } else {
            // 使用 step 事件来分隔
            const stepStart = s.toolEvents.find(ev => ev.type === 'step' && ev.current === phaseNum);
            if (stepStart) {
                const startIdx = s.toolEvents.indexOf(stepStart);
                const nextStep = s.toolEvents.find(ev => ev.type === 'step' && ev.current > phaseNum);
                const endIdx = nextStep ? s.toolEvents.indexOf(nextStep) : s.toolEvents.length;
                phaseEvents = s.toolEvents.slice(startIdx + 1, endIdx)
                    .filter(ev => ev.type === 'thought' || ev.type === 'activate');
            }
        }

        // 创建阶段卡片
        timeline.appendChild(createPhaseItem(phaseName, phaseEvents, phaseNum));
    });
}
```

---

## 🔄 模式对比

| 特性 | 直接执行模式 | 规划模式 |
|------|------------|----------|
| **初始化** | 不强制初始化规划 | 强制调用 planning_with_files init |
| **提示词** | 简单的任务描述 | 详细的规划指令 |
| **阶段追踪** | 无明确的阶段划分 | 5个默认阶段（可自定义） |
| **适用场景** | 简单任务（1-3步） | 复杂任务（>3步） |
| **计划文件** | 可能不会创建 | 必定创建 task_plan.md |

### 直接执行模式流程

```
用户输入 → 增强提示词 → Agent.think() → 直接调用工具 → 执行任务
```

**特点：**
- 快速开始，无需规划
- 适合简单、明确的任务
- Agent 自主决定如何执行

### 规划模式流程

```
用户输入 → 增强提示词（强制规划） → Agent.think()
  → 检查未初始化 → _auto_init_planning()
    → _execute_planning_init()
      → planning_with_files(init, goal, phases)
        → 创建 task_plan.md
        → 发送 phases_init 事件
  → 开始执行任务
  → 每3步读取一次计划（保持上下文）
  → 完成所有阶段
```

**特点：**
- 强制规划先行
- 明确的阶段划分
- 定期刷新计划（保持上下文）
- 适合复杂、多步骤的任务

---

## 📊 事件类型

### 前端接收到的事件类型

| 事件类型 | 来源 | 用途 | 示例 |
|---------|------|------|------|
| `log` | 后端日志 | 实时日志显示 | `INFO: Executing step...` |
| `tool_event` | 代理解析 | 工具事件（thought/activate/step） | `{"type": "thought", "content": "..."}` |
| `answer_chunk` | LLM输出 | 流式文本片段 | `{"text": "部分回复"}` |
| `file_operation_start` | 文件监控 | 文件写入开始 | `{"path": "test.js"}` |
| `file_content_chunk` | 文件监控 | 文件内容片段 | `{"chunk": "const x = 1"}` |
| `file_operation_complete` | 文件监控 | 文件写入完成 | - |
| `status` | 任务状态 | 任务完成状态 | `{"value": "done"}` |

### 特殊事件（内部生成）

| 事件类型 | 生成条件 | 用途 |
|---------|----------|------|
| `phases_init` | planning_with_files init 调用 | 初始化阶段列表 |
| `phase_update` | 阶段完成时 | 更新阶段状态 |
| `step_complete` | 步骤完成时 | 标记步骤完成 |

---

## 🔑 关键组件详解

### 1. PlanningManus (planning_manus.py)

**职责：** 强制执行规划工作流

**核心方法：**
- `_auto_init_planning()` - 自动检测并初始化规划
- `_execute_planning_init()` - 调用 planning_with_files 工具
- `_force_read_plan()` - 强制读取计划文件
- `think()` - 每次工具调用前的拦截点

**状态追踪：**
```python
_planning_initialized: bool      # 规划是否已初始化
_force_planning_mode: bool       # 是否强制规划模式
_current_phase: int             # 当前阶段
_steps_since_last_offload: int  # 距离上次卸载的步数
```

### 2. PlanningWithFiles Tool (planning_with_files.py)

**职责：** 管理规划文件和任务进度

**支持的命令：**
- `init` - 初始化任务计划
- `read_plan` - 读取当前计划
- `mark_step` - 标记步骤完成
- `complete_phase` - 完成阶段
- `update_status` - 更新当前状态
- `write_finding` - 写入发现到 findings.md

**生成的文件：**
```
workspace/{sid}/
├── task_plan.md      # 任务计划（带复选框）
├── findings.md        # 发现和数据卸载
└── progress.md        # 进度日志
```

### 3. 前端渲染 (manus.js)

**职责：** 事件处理和UI渲染

**核心方法：**
- `renderResults()` - 渲染所有结果
- `createPlanningBox()` - 创建规划分析框
- `createPhaseItem()` - 创建阶段卡片
- `calculateTaskStatus()` - 计算任务状态

**去重逻辑：**
```javascript
// 过滤空内容
if (eventData.type === 'thought' && !eventData.content?.trim()) {
    return;
}

// 检查重复
const isDuplicate = s.toolEvents.some(ev =>
    ev.type === eventData.type &&
    ev.content === eventData.content &&
    ev.timestamp === eventData.timestamp
);

if (!isDuplicate) {
    s.toolEvents.push(eventData);
}
```

---

## 🎯 完整执行示例

### 场景：用户在规划模式下创建一个计算器

#### 1. 用户输入
```
模式: 规划模式
任务: 帮我创建一个网页计算器
```

#### 2. 后端接收并增强提示词
```python
# proxy.py
enhanced_prompt = """请先使用 planning_with_files 工具制定详细的执行计划，然后逐步执行。

用户需求: 帮我创建一个网页计算器

注意：
1. 必须先调用 planning_with_files 工具来生成执行计划
2. 计划应包含详细的步骤和每个步骤的预期结果
...
"""
```

#### 3. Agent 自动初始化规划
```python
# planning_manus.py
if not self._planning_initialized:
    await self._auto_init_planning()

    # 强制规划模式，直接初始化
    if self._force_planning_mode:
        await self._execute_planning_init()
```

#### 4. 调用 planning_with_files
```python
# planning_manus.py
tool = PlanningWithFilesTool()
result = await tool.execute(
    command="init",
    goal="创建一个网页计算器",
    phases=["项目规划与需求分析", "核心功能实现", "界面设计与美化", "功能测试与验证", "文档与总结"]
)
```

#### 5. 创建规划文件
```
workspace/ej0m22q/
├── task_plan.md
├── findings.md
└── progress.md
```

#### 6. 发送 phases_init 事件
```python
# planning_with_files.py (logger.info 输出)
logger.info("Planning files initialized")
logger.info(f"Task Plan: 创建一个网页计算器")
logger.info(f"Total Phases: 5")
logger.info("Phase 1: 项目规划与需求分析")
logger.info("Phase 2: 核心功能实现")
...
```

```python
# proxy.py (_parse_tool_events 解析)
events.append({"type": "phases_init", "phases": [
    {"num": 1, "title": "项目规划与需求分析", ...},
    {"num": 2, "title": "核心功能实现", ...},
    ...
]})
```

#### 7. 前端接收并渲染
```javascript
// manus.js
if (data.type === 'tool_event') {
    const eventData = data.payload;
    if (!isDuplicate) {
        s.toolEvents.push(eventData);
    }
}

// 渲染阶段
renderResults() {
    // 提取阶段
    s.toolEvents.forEach(ev => {
        if (ev.type === 'phases_init') {
            phases = ev.phases;
        }
    });

    // 按阶段渲染
    phases.forEach((phase, idx) => {
        timeline.appendChild(createPhaseItem(
            phase.title,
            phaseEvents,
            phaseNum
        ));
    });
}
```

#### 8. 执行任务
```
Phase 1: 项目规划与需求分析
  ├─ thought: 分析需求...
  ├─ activate: write_finding
  └─ step: 标记完成

Phase 2: 核心功能实现
  ├─ thought: 开始实现...
  ├─ activate: file_create (calculator.html)
  ├─ activate: file_create (calculator.css)
  ├─ activate: file_create (calculator.js)
  └─ step: 标记完成
```

#### 9. 定期刷新计划（每3步）
```python
# planning_manus.py
if self._steps_since_last_offload >= 3:
    logger.info("⏰ TIME TO REFRESH: Reading task_plan.md")
    await self._force_read_plan()
    self._steps_since_last_offload = 0
```

#### 10. 任务完成
```python
# agent
es.close()
s.isFinished = true

# 前端
renderSidebar()  # 更新侧边栏状态
```

---

## 💡 关键设计决策

### 1. 为什么需要 PlanningManus 包装器？

**问题：** 原 Manus Agent 不会自动使用 planning_with_files

**解决：** PlanningManus 强制在每次 `think()` 时检查并初始化规划

### 2. 为什么需要日志累积？

**问题：** planning_with_files 的多行日志需要累积才能完整解析

**解决：** 使用 `log_buffer` 累积最近 100 行日志

### 3. 为什么需要事件去重？

**问题：**
- 后端可能多次解析同一批日志
- 前端可能收到重复的事件

**解决：**
- 后端使用 `sent_event_ids` 追踪已发送事件
- 前端检查 `type + content + timestamp` 去重

### 4. 为什么需要定期刷新计划？

**问题：** LLM 上下文窗口有限，可能遗忘计划内容

**解决：** 每 3 步强制读取一次 `task_plan.md`

### 5. 为什么需要数据卸载？

**问题：**
- 中间发现和思考会占用上下文
- 可能超出 LLM 的 token 限制

**解决：** 提示 Agent 将发现写入 `findings.md`

---

## 📝 配置参数

### PlanningManus 配置

```python
# planning_manus.py
COMPLEXITY_THRESHOLD: int = 3  # 复杂度阈值（>3步视为复杂）
_steps_since_last_offload: int = 0  # 步骤计数器
```

### 事件去重配置

```python
# proxy.py
log_buffer 大小: 100 行（超过时保留最新50行）
```

```javascript
// manus.js
去重字段: type + content + timestamp
```

---

## 🎓 总结

OpenManus 的任务执行逻辑是一个**三层架构**：

1. **前端层** - 事件接收、去重、渲染
2. **代理层** - 模式增强、日志解析、事件生成
3. **执行层** - 规划初始化、工具调用、进度追踪

**核心特性：**
- ✅ 强制规划模式（规划模式下）
- ✅ 阶段式执行（5个默认阶段）
- ✅ 实时反馈（SSE 流式传输）
- ✅ 事件去重（前后端双重去重）
- ✅ 自动刷新（每3步读取计划）
- ✅ 数据卸载（findings.md）

这个设计确保了复杂任务能够有序、可追踪地执行，同时保持实时反馈和灵活性。
