# Fix Agent Early Termination Bug

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 修复 Agent 在接收 LLM 第一个 token 后立即终止的问题

**Architecture:** 通过添加详细日志跟踪 agent 执行流程，定位 while 循环提前退出的根本原因

**Tech Stack:** Python asyncio, OpenAI API, SSE (Server-Sent Events)

---

## 问题分析

### 当前现象
```
14:50:26.960 | INFO | [LLM.ask_tool] Streaming response received, starting iteration...
14:50:26.963 | INFO | [TOKEN] Sending token: 我将...
14:50:26.964 | INFO | [PlanningManus session ending]
14:50:26.967 | INFO | [RUNNER] asyncio.wait_for timeout, idle_time=0.00s
```

### 关键发现
- LLM API 调用成功
- 第一个 token 成功接收并发送
- `idle_time=0.00s` 表示 agent.run() 立即返回（不是超时）
- while 循环在 `base.py:141-152` 提前退出

### 需要验证的假设
1. `self.state` 是否变为 `FINISHED` 或 `ERROR`
2. `step()` 方法是否抛出异常
3. `asyncio.create_task` 是否有问题
4. `state_context` 是否提前退出

---

## Task 1: 在 base.py run() 方法中添加循环状态日志

**Files:**
- Modify: `D:\manus\openmanus\app\agent\base.py:116-159`

### Step 1: 添加 while 循环状态日志

在 `run()` 方法中添加详细日志：

```python
async def run(
    self,
    request: Optional[str] = None,
    on_token: Optional[Callable[[str], None]] = None,
) -> str:
    """Execute the agent's main loop asynchronously."""
    if self.state != AgentState.IDLE:
        raise RuntimeError(f"Cannot run agent from state: {self.state}")

    logger.info(f"[BaseAgent.run] Starting, request={request[:50] if request else None}...")

    if request:
        self.update_memory("user", request)

    results: List[str] = []
    step_count = 0

    async with self.state_context(AgentState.RUNNING):
        logger.info(f"[BaseAgent.run] Entered RUNNING state, max_steps={self.max_steps}")

        while (
            self.current_step < self.max_steps and self.state != AgentState.FINISHED
        ):
            step_count += 1
            self.current_step += 1

            logger.info(
                f"[BaseAgent.run] Loop iteration {step_count}: "
                f"current_step={self.current_step}/{self.max_steps}, "
                f"state={self.state.value}"
            )

            try:
                logger.info(f"[BaseAgent.run] About to call step()...")
                step_result = await self.step(on_token=on_token)
                logger.info(
                    f"[BaseAgent.run] step() returned: {step_result[:100] if step_result else 'None'}..."
                )
            except Exception as e:
                logger.error(f"[BaseAgent.run] step() raised exception: {type(e).__name__}: {e}")
                raise

            # Check for stuck state
            if self.is_stuck():
                logger.warning("[BaseAgent.run] Agent is stuck, handling...")
                self.handle_stuck_state()

            results.append(f"Step {self.current_step}: {step_result}")

            logger.info(
                f"[BaseAgent.run] End of iteration {step_count}, "
                f"checking loop condition: current_step={self.current_step} < max_steps={self.max_steps}, "
                f"state={self.state.value} != FINISHED"
            )

        logger.info(
            f"[BaseAgent.run] While loop exited. Reason: "
            f"current_step={self.current_step}, max_steps={self.max_steps}, state={self.state.value}"
        )

    logger.info(f"[BaseAgent.run] Exited state_context, cleaning up...")

    await SANDBOX_CLIENT.cleanup()

    logger.info(f"[BaseAgent.run] Returning results: {len(results)} steps")
    return "\n".join(results) if results else "No steps executed"
```

### Step 2: 运行测试

运行: 重启服务器 `python -m app.main`，然后在前端输入测试查询

预期: 在 `server_debug.log` 中看到详细的循环执行日志

### Step 3: 提交

```bash
git add D:\manus\openmanus\app\agent\base.py
git commit -m "debug: add detailed logging to base.run() method"
```

---

## Task 2: 在 state_context 中添加异常跟踪

**Files:**
- Modify: `D:\manus\openmanus\app\agent\base.py:58-82`

### Step 1: 添加异常和状态转换日志

```python
@asynccontextmanager
async def state_context(self, new_state: AgentState):
    """Context manager for safe agent state transitions."""
    if not isinstance(new_state, AgentState):
        raise ValueError(f"Invalid state: {new_state}")

    previous_state = self.state
    logger.info(
        f"[BaseAgent.state_context] State transition: "
        f"{previous_state.value} -> {new_state.value}"
    )

    self.state = new_state
    try:
        logger.info(f"[BaseAgent.state_context] Entered {new_state.value} state, yielding...")
        yield
        logger.info(f"[BaseAgent.state_context] Exiting {new_state.value} state normally")
    except Exception as e:
        logger.error(
            f"[BaseAgent.state_context] Exception in {new_state.value} state: "
            f"{type(e).__name__}: {e}"
        )
        self.state = AgentState.ERROR
        raise e
    finally:
        logger.info(
            f"[BaseAgent.state_context] Finally: reverting {self.state.value} -> {previous_state.value}"
        )
        self.state = previous_state
```

### Step 2: 运行测试

运行: 重启服务器，输入测试查询

预期: 能看到状态转换的完整日志

### Step 3: 提交

```bash
git add D:\manus\openmanus\app\agent\base.py
git commit -m "debug: add state transition logging"
```

---

## Task 3: 在 planning_manus.py step() 方法中添加日志

**Files:**
- Modify: `D:\manus\openmanus\app\agent\planning_manus.py`

### Step 1: 找到 step() 方法

查找 `async def step()` 方法的位置

### Step 2: 添加入口和出口日志

在 step() 方法开始和结束处添加日志：

```python
async def step(self, on_token: Optional[Callable[[str], None]] = None) -> str:
    logger.info(f"[{self.__class__.__name__}.step] Starting, on_token={'yes' if on_token else 'no'}")

    try:
        # ... 现有逻辑 ...

        result = "..."  # step 的返回值
        logger.info(f"[{self.__class__.__name__}.step] Returning: {result[:100] if result else 'None'}...")
        return result
    except Exception as e:
        logger.error(f"[{self.__class__.__name__}.step] Exception: {type(e).__name__}: {e}")
        raise
```

### Step 3: 运行测试

### Step 4: 提交

```bash
git add D:\manus\openmanus\app\agent\planning_manus.py
git commit -m "debug: add step() method logging"
```

---

## Task 4: 在 toolcall.py think() 方法中添加日志

**Files:**
- Modify: `D:\manus\openmanus\app\agent\toolcall.py:55-97`

### Step 1: 在 think() 方法返回前添加日志

```python
async def think(self, on_token: Optional[Callable[[str], None]] = None) -> bool:
    logger.info(f"[ToolCallAgent.think] Starting think(), messages count: {len(self.messages)}")

    await self._maybe_compact()
    self._current_on_token = on_token

    if self.next_step_prompt:
        user_msg = Message.user_message(self.next_step_prompt)
        self.messages += [user_msg]

    try:
        logger.info(
            f"[ToolCallAgent.think] About to call llm.ask_tool(), "
            f"tool_choices={self.tool_choices}, type={type(self.tool_choices)}"
        )

        response = await self.llm.ask_tool(
            messages=self.messages,
            system_msgs=([Message.system_message(self.system_prompt)] if self.system_prompt else None),
            tools=self.available_tools.to_params(),
            tool_choice=self.tool_choices,
            on_token=on_token,
        )

        logger.info(
            f"[ToolCallAgent.think] llm.ask_tool() returned successfully, "
            f"response type: {type(response)}"
        )

        # ... 处理 response 的现有逻辑 ...

        logger.info(f"[ToolCallAgent.think] Returning True (action executed)")
        return True

    except ValueError as e:
        logger.error(f"[ToolCallAgent.think] ValueError raised: {e}")
        raise
    except Exception as e:
        logger.error(f"[ToolCallAgent.think] Exception caught: {type(e).__name__}: {e}")
        raise
```

### Step 2: 运行测试

### Step 3: 提交

```bash
git add D:\manus\openmanus\app\agent\toolcall.py
git commit -m "debug: enhance think() method logging"
```

---

## Task 5: 在 proxy.py 中跟踪 task 创建和完成

**Files:**
- Modify: `D:\manus\openmanus\app\proxy.py:679-704`

### Step 1: 添加 asyncio.task 状态跟踪

```python
# 创建任务前
logger.info(f"[RUNNER] Creating asyncio task for agent.run()...")

run_task = asyncio.create_task(agent.run(enhanced_prompt, on_token=on_token))
logger.info(f"[RUNNER] Task created: {run_task}, task.done()={run_task.done()}")

# 等待循环中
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
        initial_timeout = 1.0
        idle_time = time.time() - last_activity
        logger.info(
            f"[RUNNER] asyncio.wait_for timeout, "
            f"idle_time={idle_time:.2f}s, "
            f"task.done()={run_task.done()}"
        )

        if idle_time > idle_timeout:
            logger.error(f"[RUNNER] Idle timeout exceeded, cancelling task")
            run_task.cancel()
```

### Step 2: 运行测试

### Step 3: 提交

```bash
git add D:\manus\openmanus\app\proxy.py
git commit -m "debug: add asyncio.task tracking"
```

---

## Task 6: 分析日志并定位问题

**Files:**
- None (分析任务)

### Step 1: 重启服务器并触发问题

运行:
```bash
cd D:\manus\openmanus
python -m app.main
```

在前端输入: "帮我写一个电子闹钟的网页"

### Step 2: 收集完整日志

查看 `D:\manus\openmanus\server_debug.log`，特别关注：
1. `[BaseAgent.run] Loop iteration` - 循环执行了几次？
2. `[BaseAgent.run] step() returned` - step() 是否正常返回？
3. `[BaseAgent.run] While loop exited` - 退出原因是什么？
4. `[BaseAgent.state_context]` - 状态转换是否正常？

### Step 3: 确定问题根因

根据日志分析，可能的情况：

**情况 A：step() 只执行了一次就返回**
- 检查 step() 内部是否有提前返回的逻辑
- 检查 think() 是否正常完成

**情况 B：state 变为 FINISHED**
- 检查谁设置了 state = FINISHED
- 可能是 PlanningManus 的特殊逻辑

**情况 C：异常被捕获但没有重新抛出**
- 检查所有的 try-except 块
- 确保异常不会静默失败

### Step 4: 创建修复计划

根据分析结果，在 `docs/plans/2025-02-03-fix-agent-root-cause.md` 中创建具体修复计划

---

## Task 7: 根据根因实施修复

**具体步骤取决于 Task 6 的分析结果**

### 可能的修复方向：

#### 修复 A：如果 step() 提前返回
检查 `planning_manus.py` 和 `toolcall.py` 中是否有提前返回的逻辑，例如：
```python
if not response:
    return False  # 可能的罪魁祸首
```

#### 修复 B：如果 state 状态问题
检查 `PlanningManusV2Direct` 是否有特殊的状态管理逻辑

#### 修复 C：如果是 asyncio 任务问题
可能需要调整 `asyncio.create_task` 的使用方式

### Step 1: 实施修复
### Step 2: 运行测试
### Step 3: 提交
### Step 4: 验证完整流程（测试电子闹钟任务）

---

## 验收标准

1. ✅ Agent 能够连续执行多个 step，而不是在第一个 token 后终止
2. ✅ 日志显示完整的执行流程
3. ✅ 能够完成完整任务（如：创建电子闹钟网页）
4. ✅ 没有异常终止或静默失败

---

## 预期日志输出示例

### 正常流程应该看到：
```
[BaseAgent.run] Starting, request=帮我写一个电子闹钟...
[BaseAgent.state_context] State transition: IDLE -> RUNNING
[BaseAgent.run] Entered RUNNING state, max_steps=50
[BaseAgent.run] Loop iteration 1: current_step=1/50, state=RUNNING
[BaseAgent.run] About to call step()...
[PlanningManus.step] Starting...
[ToolCallAgent.think] Starting think()...
[ToolCallAgent.think] About to call llm.ask_tool()...
[LLM.ask_tool] Calling streaming API...
[TOKEN] Sending token: 我将...
[TOKEN] Sending token: 帮你...
...
[ToolCallAgent.think] llm.ask_tool() returned successfully
[ToolCallAgent.think] Returning True
[PlanningManus.step] Returning: Tool executed
[BaseAgent.run] step() returned: Tool executed
[BaseAgent.run] End of iteration 1, checking loop condition...
[BaseAgent.run] Loop iteration 2: current_step=2/50, state=RUNNING
... (继续执行)
```

### 异常流程（当前问题）：
```
[BaseAgent.run] Loop iteration 1: current_step=1/50, state=RUNNING
[TOKEN] Sending token: 我将...
[BaseAgent.run] While loop exited. Reason: ...  # 立即退出！
```

---

## 相关文件参考

- `D:\manus\openmanus\app\agent\base.py` - Agent 基类和 run() 循环
- `D:\manus\openmanus\app\agent\planning_manus.py` - Planning Agent 实现
- `D:\manus\openmanus\app\agent\toolcall.py` - Tool 调用逻辑
- `D:\manus\openmanus\app\llm.py` - LLM API 封装
- `D:\manus\openmanus\app\proxy.py` - SSE 端点和任务调度
- `D:\manus\openmanus\server_debug.log` - 调试日志

---

## 下一步

**完成此调试计划后，根据发现的根本原因创建具体修复计划。**
