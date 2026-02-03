# app/agent/planning_manus.py
"""
Planning Manus Agent - Enhanced Manus with ENFORCED planning-with-files methodology
This wrapper agent FORCES the Manus agent to follow the planning workflow
"""
import re
from typing import Optional, Callable, Awaitable, Dict, Any
from pydantic import Field

from app.agent.manus import Manus
from app.logger import logger
from app.schema import Message, ToolCall


class PlanningManus(Manus):
    """
    Enhanced Manus agent that ENFORCES planning-with-files methodology.

    Key differences from Manus:
    - Auto-detects complex tasks (>3 steps)
    - Forces planning initialization
    - Intercepts tool calls to enforce read_plan before decisions
    - Tracks phase completion
    """

    # Planning state (moved to __init__ to avoid Pydantic field issues)
    # _planning_initialized: bool = False  # ← Use instance attribute instead
    # _force_planning_mode: bool = False  # ← Set externally by proxy.py
    _current_phase: int = 1
    _total_phases: int = 0
    _last_read_plan_step: int = 0  # Track when plan was last read
    _steps_since_last_offload: int = 0  # Track steps for data offloading
    _steps_since_last_recite: int = 0  # Track steps since last recitation
    _steps_since_last_current_step: int = 0  # Track steps since last get_current_step
    _current_step_info: str = ""  # Cache current step info
    _view_operation_count: int = 0  # Track view/read operations for 2-Action Rule
    _last_tool_success: bool = False  # Track if last tool execution was successful
    _current_step_num: int = 0  # Track current step number for auto-marking

    # Task complexity threshold
    COMPLEXITY_THRESHOLD: int = 3  # More than 3 steps = complex

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Keep planning_with_files tool available so agent can use it
        # PlanningManus just enforces when to use it via think() override

        # === Planning State (Instance Attributes) ===
        # Use instance attributes to avoid Pydantic V2 field persistence issues
        self._planning_initialized = False
        self._force_planning_mode = False  # Will be set by proxy.py if needed

        # === Hooks Support ===
        # Hooks allow custom code execution at specific points in the agent lifecycle
        # Note: Set as instance attributes to avoid Pydantic V2 field naming restrictions
        self._pre_tool_use_hooks = []
        self._post_tool_use_hooks = []
        self._stop_hooks = []

    def register_pre_tool_use_hook(self, hook: Callable[[str, Dict[str, Any]], Awaitable[None]]):
        """Register a PreToolUse hook - called before tool execution"""
        self._pre_tool_use_hooks.append(hook)
        logger.info(f"✅ PreToolUse hook registered: {hook.__name__ if hasattr(hook, '__name__') else 'anonymous'}")

    def register_post_tool_use_hook(self, hook: Callable[[str, Dict[str, Any], Any], Awaitable[None]]):
        """Register a PostToolUse hook - called after tool execution"""
        self._post_tool_use_hooks.append(hook)
        logger.info(f"✅ PostToolUse hook registered: {hook.__name__ if hasattr(hook, '__name__') else 'anonymous'}")

    def register_stop_hook(self, hook: Callable[[], Awaitable[None]]):
        """Register a Stop hook - called when agent session ends"""
        self._stop_hooks.append(hook)
        logger.info(f"✅ Stop hook registered: {hook.__name__ if hasattr(hook, '__name__') else 'anonymous'}")

    async def execute_tool(self, command: ToolCall) -> str:
        """
        Override execute_tool to add hooks support.

        Hooks are called:
        - PreToolUse: Before tool execution
        - PostToolUse: After tool execution
        """
        if not command or not command.function or not command.function.name:
            return "Error: Invalid command format"

        import json
        tool_name = command.function.name
        try:
            args = json.loads(command.function.arguments or "{}")
        except json.JSONDecodeError:
            return "Error: Invalid JSON format for tool arguments"

        # === PreToolUse Hook ===
        for hook in self._pre_tool_use_hooks:
            try:
                await hook(tool_name, args)
            except Exception as e:
                logger.warning(f"⚠️ PreToolUse hook '{hook.__name__ if hasattr(hook, '__name__') else 'anonymous'}' failed: {e}")

        # Execute the tool using parent's implementation
        result = await super().execute_tool(command)

        # === PostToolUse Hook ===
        for hook in self._post_tool_use_hooks:
            try:
                await hook(tool_name, args, result)
            except Exception as e:
                logger.warning(f"⚠️ PostToolUse hook '{hook.__name__ if hasattr(hook, '__name__') else 'anonymous'}' failed: {e}")

        return result

    async def cleanup(self):
        """
        Override cleanup to add Stop hook support.

        Stop hooks are called when the agent session ends.
        """
        logger.info("🏁 PlanningManus session ending - calling Stop hooks...")

        # === Stop Hooks ===
        for hook in self._stop_hooks:
            try:
                await hook()
            except Exception as e:
                logger.warning(f"⚠️ Stop hook '{hook.__name__ if hasattr(hook, '__name__') else 'anonymous'}' failed: {e}")

        # Call parent's cleanup
        await super().cleanup()
        logger.info("✅ PlanningManus cleanup complete")

    async def think(self, on_token=None):
        """
        Override think method to enforce planning workflow.
        This is called before EVERY tool use.
        """
        logger.info(f"[THINK] Starting think() method, planning_initialized={self._planning_initialized}")

        # Check if this is a complex task
        if not self._planning_initialized:
            logger.info(f"[THINK] Auto-initializing planning...")
            await self._auto_init_planning()

        # === 优先级2: 让Agent真正使用steps ===
        # 每次think时都读取当前step，确保Agent专注于当前任务
        await self._inject_current_step()

        # === 自动step完成标记 ===
        # 检测上一次工具执行是否成功，如果成功则自动标记当前step为完成
        await self._check_and_auto_mark_step()

        # === 2-Action Rule: 每2次view操作后提醒保存findings ===
        # 这是Manus的关键规则：防止multimodal信息丢失
        last_tool = self._get_last_executed_tool()
        if last_tool in ["str_replace_editor", "browser_use_tool", "Read"]:
            # 检查是否是view/read操作（不是write/edit）
            last_command = self._get_last_planning_command()
            is_view_operation = (
                last_tool == "str_replace_editor" and last_command not in ["Write", "Edit", "create"]
            ) or last_tool in ["Read", "browser_use_tool"]

            if is_view_operation:
                self._view_operation_count += 1

                if self._view_operation_count >= 2:
                    logger.warning("💾 2-ACTION RULE: Consider saving findings to prevent data loss")
                    # 注入提醒到messages
                    reminder = Message.system_message(
                        """💾 **2-ACTION RULE TRIGGERED**

You've performed 2 view/read operations. IMPORTANT: Save any key findings to findings.md NOW to prevent context loss.

This prevents multimodal information from being lost when context fills up.

Action: Use planning_with_files(command="write_finding", finding="...", category="Discovery")
"""
                    )
                    self.messages.append(reminder)
                    self._view_operation_count = 0

        # Increment step counter for recitation
        self._steps_since_last_recite += 1

        # Recitation: 每N步或检测到关键工具调用后，重写todo.md到上下文末尾
        # 这是OpenManus的核心机制 - 锚定注意力，缓解"lost in the middle"
        should_recite = False

        # 获取 recitation 间隔（V2 可覆盖此方法来改变频率）
        recitation_interval = self._get_recitation_interval() if hasattr(self, '_get_recitation_interval') else 2

        # 条件1: 每 N 步触发一次 recitation
        if self._steps_since_last_recite >= recitation_interval:
            should_recite = True
            logger.info(f"🔄 RECITATION TRIGGER: {self._steps_since_last_recite} steps completed")

        # 条件2: 检测到最近的工具调用是phase相关的
        last_tool = self._get_last_executed_tool()
        if last_tool in ["planning_with_files"]:
            # 进一步检查命令类型
            last_command = self._get_last_planning_command()
            if last_command in ["complete_phase", "mark_step"]:
                should_recite = True
                logger.info(f"🔄 RECITATION TRIGGER: Planning command '{last_command}' executed")

        if should_recite:
            await self._force_recite()
            self._steps_since_last_recite = 0

        # Enforce: Read plan before decisions (every 3 steps, more frequent)
        self._last_read_plan_step += 1
        if self._last_read_plan_step >= 3:
            logger.warning(f"⏰ TIME TO REFRESH: Reading task_plan.md after {self._last_read_plan_step} steps")
            await self._force_read_plan()
            self._last_read_plan_step = 0

        # Enforce: Data offloading (every 3 steps)
        self._steps_since_last_offload += 1
        if self._steps_since_last_offload >= 3:
            logger.warning("💾 OFFLOAD NEEDED: Consider saving discoveries to findings.md")
            # We don't force this, just remind
            self._steps_since_last_offload = 0

        # Enforce: Plan alignment check before major actions
        await self._enforce_plan_alignment()

        # Call parent's think method
        logger.info(f"[THINK] About to call parent's think() method")
        result = await super().think(on_token)
        logger.info(f"[THINK] Parent's think() returned: {result}")
        return result

    async def step(self, on_token=None):
        """Execute a single step: think and act."""
        logger.info(f"[STEP] PlanningManus.step() called, on_token={on_token is not None}")
        try:
            result = await super().step(on_token=on_token)
            logger.info(f"[STEP] super().step() returned: {result[:100] if result else None}")
            return result
        except Exception as e:
            logger.error(f"[STEP] Exception in step(): {e}")
            raise

    def _get_last_executed_tool(self) -> str:
        """从最近的messages中提取最后执行的工具名称"""
        if not self.messages:
            return ""

        # 从后往前查找最近的一个tool消息
        for msg in reversed(self.messages):
            if msg.role == "tool" and msg.tool_calls:
                # 提取工具名称
                for call in msg.tool_calls:
                    if call.function and call.function.name:
                        return call.function.name

        return ""

    def _get_last_planning_command(self) -> str:
        """提取最近的planning_with_files命令"""
        if not self.messages:
            return ""

        # 从后往前查找最近的assistant消息中是否有planning_with_files调用
        for msg in reversed(self.messages):
            if msg.role == "assistant" and msg.tool_calls:
                for call in msg.tool_calls:
                    if (call.function and call.function.name == "planning_with_files"
                            and call.function.arguments):
                        try:
                            import json
                            args = json.loads(call.function.arguments)
                            return args.get("command", "")
                        except:
                            pass

        return ""

    async def _auto_init_planning(self):
        """Automatically initialize planning for complex tasks or when forced"""
        # If forced planning mode is enabled, initialize immediately
        if self._force_planning_mode:
            logger.info("🎯 FORCED PLANNING MODE: Initializing planning-with-files...")
            await self._execute_planning_init()
            return

        # Analyze the task complexity
        messages_text = " ".join([m.content for m in self.messages if m.content])
        complexity_indicators = [
            "create", "build", "implement", "develop", "design",
            "multi", "multiple", "steps", "phases", "stages"
        ]

        complexity_score = sum(
            1 for indicator in complexity_indicators
            if indicator in messages_text.lower()
        )

        if complexity_score >= self.COMPLEXITY_THRESHOLD:
            logger.info(f"🎯 COMPLEX TASK DETECTED (score: {complexity_score})")
            logger.info("📋 Auto-initializing planning-with-files...")
            await self._execute_planning_init()

    async def _execute_planning_init(self):
        """Execute the planning_with_files init command"""
        from app.tool.planning_with_files import PlanningWithFilesTool
        # Note: 're' is imported at the top of the file

        # ✅ 立即设置标志，防止并发调用
        self._planning_initialized = True
        logger.info(f"[INIT] Set _planning_initialized = True")

        try:
            tool = PlanningWithFilesTool()

            # Get the task description from user messages
            user_messages = [m for m in self.messages if m.role == "user"]
            raw_content = user_messages[0].content if user_messages else "Execute task"

            # Extract the actual user requirement from enhanced prompt
            # The enhanced prompt format is: "请先使用 planning_with_files 工具制定详细的执行计划，然后逐步执行。\n\n用户需求: {actual_requirement}\n\n注意：..."
            if "用户需求:" in raw_content:
                match = re.search(r'用户需求:\s*(.+?)(?:\n\n注意：|\n\n\*\*|$)', raw_content, re.DOTALL)
                if match:
                    goal = match.group(1).strip()
                else:
                    goal = raw_content
            else:
                goal = raw_content

            # Provide default phases if agent doesn't specify them
            # This will be used when forcing initialization
            default_phases = [
                "项目规划与需求分析",
                "核心功能实现",
                "界面设计与美化",
                "功能测试与验证",
                "文档与总结"
            ]

            # Call init command with goal and phases parameters
            logger.info(f"📋 Calling planning_with_files(command='init', goal='{goal[:50]}...', phases={default_phases})")
            result = await tool.execute(
                command="init",
                goal=goal,
                phases=default_phases
            )

            # ✅ 只有在真正创建新计划时才注入消息
            # 如果文件已存在，result.output 会包含 "already initialized" 提示
            # 这种情况下读取现有计划并注入，让 agent 继续执行
            if result.output and "already initialized" not in result.output.lower():
                plan_summary = Message.system_message(
                    f"✅ **任务计划已创建**\n\n{result.output}\n\n"
                    "🎯 请严格按照这个计划执行。每个阶段开始前使用 planning_with_files(command='mark_step', step_num=X) 标记进度。\n"
                )
                self.messages.append(plan_summary)
                logger.info("✅ Planning plan injected into agent context")
            elif "already initialized" in result.output.lower():
                # ✅ 文件已存在，读取现有计划并注入，让 agent 继续执行
                logger.info("ℹ️ Planning files already exist, reading existing plan")
                read_result = await tool.execute(command="read_plan")
                if read_result.output:
                    plan_summary = Message.system_message(
                        f"📋 **现有任务计划**\n\n{read_result.output}\n\n"
                        "🎯 请严格按照这个计划继续执行。每个阶段开始前使用 planning_with_files(command='mark_step', step_num=X) 标记进度。\n"
                    )
                    self.messages.append(plan_summary)
                    logger.info("✅ Existing plan injected, agent should continue execution")

        except Exception as e:
            logger.error(f"❌ Failed to initialize planning: {e}")
            # Fallback: just add instruction message
            planning_instruction = Message.system_message(
                """🎯 **任务规划要求**

请使用 planning_with_files(command="init", goal="任务描述", phases=["阶段1", "阶段2", ...]) 工具创建任务计划。

计划应包含 3-7 个主要阶段（Phases），每个阶段有明确的步骤。

创建计划后，请严格按照计划执行。"""
            )
            self.messages.insert(0, planning_instruction)

    async def _force_read_plan(self):
        """Force the agent to read the plan"""
        from app.tool.planning_with_files import PlanningWithFilesTool

        tool = PlanningWithFilesTool()
        result = await tool.execute(command="read_plan")

        # Inject the plan into messages as a system reminder
        plan_content = result.output if result.output else ""
        reminder = Message.system_message(
            f"⚠️ PLAN REFRESH (after {self._last_read_plan_step} steps):\n\n{plan_content}\n\n"
            "🎯 CRITICAL: You MUST stick to this plan. Do NOT add new steps or change direction.\n"
            "If you discover new requirements, update the plan FIRST using planning_with_files(command='update_plan'), then proceed."
        )
        self.messages.append(reminder)

        logger.info("✅ Plan refreshed into attention window")

    async def _force_recite(self):
        """
        Force recitation: 重写todo.md到上下文末尾，锚定注意力。

        这是OpenManus的核心机制：
        - 把最重要的全局信息（目标、进度、待办）推到上下文末尾
        - 缓解"lost in the middle"问题
        - 相当于给模型戴了一个"紧箍咒"
        """
        from app.tool.planning_with_files import PlanningWithFilesTool

        tool = PlanningWithFilesTool()
        result = await tool.execute(command="recite")

        # 将recitation注入到上下文末尾
        recitation_content = result.output if result.output else ""

        # 使用特殊的标记，让这个recitation更容易被注意到
        recitation_message = Message.system_message(
            f"""🔄 === RECITATION: ATTENTION ANCHOR ===

{recitation_content}

⚠️ **REMINDER**: This is your CURRENT STATE. Stay focused!
"""
        )
        self.messages.append(recitation_message)

        logger.info("✅ Recitation injected into context window - Attention anchored")

    async def _inject_current_step(self):
        """
        注入当前step信息到上下文。

        这是优先级2的核心：让Agent真正使用steps，而不是只是写在文件里。
        每次think()时都调用，确保Agent专注于当前step。
        """
        if not self._planning_initialized:
            return

        from app.tool.planning_with_files import PlanningWithFilesTool

        tool = PlanningWithFilesTool()
        result = await tool.execute(command="get_current_step")

        # 将当前step信息注入到上下文
        step_content = result.output if result.output else ""

        # 使用特殊的标记，确保这个信息被注意到
        step_message = Message.system_message(
            f"""📍 === IMMEDIATE TASK - READ THIS FIRST ===

{step_content}

---
⚠️ **CRITICAL**: Focus ONLY on this step. Do NOT pursue tangents.
🎯 Complete this step, then mark it as complete.
"""
        )
        self.messages.append(step_message)

        # 缓存当前step信息，用于后续判断是否完成
        self._current_step_info = step_content

        # 解析当前step编号（用于自动标记）
        step_match = re.search(r'🎯 Step (\d+)/', step_content)
        if step_match:
            self._current_step_num = int(step_match.group(1))
            logger.info(f"✅ Current step number parsed: {self._current_step_num}")
        else:
            self._current_step_num = 0

        logger.info("✅ Current step injected into context")

    async def _check_and_auto_mark_step(self):
        """
        检测工具执行是否成功，如果成功则自动标记当前step为完成。

        这个机制让Agent不需要手动调用mark_step()，提高工作效率。
        """
        if not self._planning_initialized or self._current_step_num == 0:
            return

        # 检测最近的工具执行是否成功
        if not self._check_last_tool_success():
            return

        # 检查是否是可自动标记的操作
        # 某些操作不应该自动标记step（如view、read操作）
        last_tool = self._get_last_executed_tool()
        if last_tool in ["Read"]:
            # view操作不应该自动标记step
            return

        # 自动标记当前step为完成
        logger.info(f"🎯 AUTO-MARK: Tool '{last_tool}' succeeded, auto-marking step {self._current_step_num}")

        try:
            from app.tool.planning_with_files import PlanningWithFilesTool
            tool = PlanningWithFilesTool()
            result = await tool.execute(command="mark_step", step_num=self._current_step_num)

            # 注入标记结果到上下文
            if result.output:
                mark_message = Message.system_message(
                    f"✅ {result.output}\n\n💡 Step automatically marked as complete after successful tool execution."
                )
                self.messages.append(mark_message)

        except Exception as e:
            logger.warning(f"⚠️ Failed to auto-mark step {self._current_step_num}: {e}")

    def _check_last_tool_success(self) -> bool:
        """
        检测最近的工具执行是否成功。

        判断标准：
        1. 最近的消息是tool消息
        2. tool消息中没有包含错误信息
        3. tool执行完成（没有中断或超时）
        """
        if not self.messages:
            return False

        # 从后往前查找最近的一个tool消息
        for msg in reversed(self.messages):
            if msg.role == "tool":
                # 检查是否包含错误信息
                content = msg.content.lower() if msg.content else ""
                error_indicators = [
                    "error:", "failed", "exception", "traceback",
                    "tool error", "❌", "not found", "cannot"
                ]

                # 如果包含错误指示器，认为执行失败
                if any(indicator in content for indicator in error_indicators):
                    return False

                # 如果有内容且没有错误，认为执行成功
                if msg.content and len(msg.content) > 0:
                    return True

        return False

    async def _enforce_plan_alignment(self):
        """Check if current action aligns with the plan before execution"""
        if not self._planning_initialized:
            return

        # Check recent messages to see what the agent is about to do
        recent_messages = self.messages[-3:] if len(self.messages) >= 3 else self.messages
        recent_text = " ".join([m.content for m in recent_messages]).lower()

        # Keywords that indicate potential deviation
        deviation_indicators = [
            "i also want to", "let me also", "while i'm here",
            "i noticed", "by the way", "incidentally",
            "i could also", "might as well", "additionally"
        ]

        # Check for potential deviation
        has_deviation = any(indicator in recent_text for indicator in deviation_indicators)

        if has_deviation:
            logger.warning("⚠️ POTENTIAL DEVIATION DETECTED!")
            logger.warning("Reminding agent to stick to the plan...")

            # Inject a strict reminder
            reminder = Message.system_message(
                "🚨 PLAN ADHERENCE WARNING:\n\n"
                "I detected you might be deviating from the plan. Remember:\n"
                "1. Your PRIMARY goal is to complete the CURRENT step in task_plan.md\n"
                "2. Do NOT add 'nice-to-have' features or optimizations\n"
                "3. Do NOT pursue tangents or 'while I'm here' ideas\n"
                "4. If something is genuinely important, update the plan FIRST\n\n"
                "Return to the current step immediately!"
            )
            self.messages.append(reminder)


    @classmethod
    async def create(cls, **kwargs) -> "PlanningManus":
        """Factory method to create and properly initialize a PlanningManus instance."""
        instance = cls(**kwargs)
        await instance.initialize_mcp_servers()
        instance._initialized = True
        return instance


"""
=== HOOKS USAGE EXAMPLE ===

The hooks mechanism allows you to execute custom code at specific points in the agent lifecycle:

```python
# Create a PlanningManus instance
agent = await PlanningManus.create()

# Example 1: Log all tool executions
async def log_tool_use(tool_name: str, args: Dict[str, Any]):
    print(f"🔧 Executing tool: {tool_name} with args: {args}")

agent.register_pre_tool_use_hook(log_tool_use)

# Example 2: Auto-save findings after browser operations
async def auto_save_findings(tool_name: str, args: Dict[str, Any], result: Any):
    if tool_name == "browser_use_tool" and result:
        # Auto-save to findings.md
        from app.tool.planning_with_files import PlanningWithFilesTool
        tool = PlanningWithFilesTool()
        await tool.execute(
            command="write_finding",
            finding=f"Browser operation completed: {result[:200]}...",
            category="Browser Activity"
        )

agent.register_post_tool_use_hook(auto_save_findings)

# Example 3: Generate final report on session end
async def generate_final_report():
    from app.tool.planning_with_files import PlanningWithFilesTool
    tool = PlanningWithFilesTool()
    result = await tool.execute(command="review_progress")
    print(f"📊 FINAL REPORT:\\n{result.output}")

agent.register_stop_hook(generate_final_report)

# Run the agent
result = await agent.run("Your task here")
```

Hook Types:
- PreToolUse: Execute custom logic BEFORE tool execution
  - Parameters: (tool_name: str, args: Dict[str, Any])
  - Use case: Validation, logging, parameter modification

- PostToolUse: Execute custom logic AFTER tool execution
  - Parameters: (tool_name: str, args: Dict[str, Any], result: Any)
  - Use case: Result processing, auto-save, step completion

- Stop: Execute custom logic when agent session ends
  - Parameters: None
  - Use case: Final reports, cleanup, state saving
"""


