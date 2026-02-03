# app/tool/planning_with_files.py
"""
Planning with Files Tool - Enhanced planning with file persistence
Implements planning-with-files methodology:
1. Read-Before-Decide: Force reading task_plan.md before decisions
2. Data Offloading: Write findings to disk instead of keeping in context
3. State Commit: Persist state updates to task_plan.md
"""
import os
import re
from typing import Literal, Optional, ClassVar
from app.tool.base import BaseTool, ToolResult
from app.exceptions import ToolError
from app.logger import logger
from app.config import config


class PlanningWithFilesTool(BaseTool):
    """
    Enhanced planning tool with file persistence.
    Implements planning-with-files methodology for complex tasks.
    """

    name: str = "planning_with_files"
    description: str = """
Planning with Files Tool - For complex tasks requiring persistent working memory.

PHASE 1 - READ-BEFORE-DECIDE: Always read task_plan.md before making decisions
PHASE 2 - DATA OFFLOADING: Write large content to findings.md instead of context
PHASE 3 - STATE COMMIT: Update task_plan.md status after completing each phase

CRITICAL: Before ANY code change, MUST execute: read_plan()
    """

    parameters: dict = {
        "type": "object",
        "properties": {
            "command": {
                "description": "Command to execute",
                "enum": [
                    "init",           # Initialize planning files
                    "read_plan",      # Read task_plan.md (MANDATORY before decisions)
                    "read_findings",  # Read findings.md
                    "read_progress",  # Read progress.md
                    "write_finding",  # Offload data to findings.md
                    "update_status",  # Update current phase status
                    "complete_phase", # Mark current phase as complete
                    "add_error",      # Log error to plan
                    "get_status",     # Get current status
                    "mark_step",      # Mark a specific step as complete
                    "add_step",       # Add a new step to current phase
                    "review_progress", # Review overall progress
                    "recite",         # Recitation: 重写todo.md到上下文末尾，锚定注意力
                    "get_current_step", # 获取当前应该执行的step（用于引导Agent行动）
                    "get_current_phase", # 获取当前phase编号和标题（明确当前位置）
                    "session_catchup", # Session Recovery: 从历史会话恢复未同步上下文
                ],
                "type": "string",
            },
            "goal": {
                "description": "Goal statement (for init command)",
                "type": "string",
            },
            "phases": {
                "description": "List of phases (for init command)",
                "type": "array",
                "items": {"type": "string"},
            },
            "current_phase": {
                "description": "Current phase number (for update_status)",
                "type": "integer",
            },
            "finding": {
                "description": "Finding to write to findings.md",
                "type": "string",
            },
            "category": {
                "description": "Category for finding (e.g., 'Discovery', 'Error', 'Decision')",
                "type": "string",
            },
            "error": {
                "description": "Error message to log",
                "type": "string",
            },
            "attempt": {
                "description": "Attempt number for error",
                "type": "integer",
            },
            "resolution": {
                "description": "How error was resolved",
                "type": "string",
            },
            "step_num": {
                "description": "Step number to mark (for mark_step)",
                "type": "integer",
            },
            "step_text": {
                "description": "Step text to add (for add_step)",
                "type": "string",
            },
        },
        "required": ["command"],
    }

    # File paths (class constants, not model fields) - only filenames
    TASK_PLAN_FILE: ClassVar[str] = "task_plan.md"
    FINDINGS_FILE: ClassVar[str] = "findings.md"
    PROGRESS_FILE: ClassVar[str] = "progress.md"

    def _get_full_path(self, filename: str) -> str:
        """Get full path for a planning file, using current workspace directory."""
        # Use current working directory (which should be session-specific)
        # If we're in a session-specific directory, use it
        cwd = os.getcwd()
        workspace_root = str(config.workspace_root)

        # If current directory is the workspace root or a subdirectory, use current directory
        if cwd.startswith(workspace_root):
            return os.path.join(cwd, filename)
        else:
            # Fallback to workspace root
            return os.path.join(workspace_root, filename)

    def _file_exists(self, filename: str) -> bool:
        """Check if a planning file exists."""
        return os.path.exists(self._get_full_path(filename))

    def _open_file(self, filename: str, mode: str = "r"):
        """Open a planning file with proper encoding."""
        return open(self._get_full_path(filename), mode, encoding="utf-8")

    # Task plan template (class constant)
    TASK_PLAN_TEMPLATE: ClassVar[str] = """# Task Plan: {goal}

## 🎯 Goal
{goal}

## 📍 Current Phase
**Phase {current_phase}**

## 📋 Execution Plan
{phases}

## 📊 Progress Summary
- **Total Phases:** {total_phases}
- **Current Phase:** {current_phase}
- **Overall Progress:** {progress}%

## ❌ Errors Encountered
| Error | Attempt | Resolution |
|-------|---------|------------|
| None yet | - | - |

## 💡 Key Decisions
*Initial state - no decisions yet*

---

**⚠️ CRITICAL REMINDERS:**
1. ✅ Read this plan before ANY action
2. ✅ Mark steps complete as you finish them
3. ✅ Update phase status after completing all steps
4. ✅ Keep focus on CURRENT STEP ONLY
"""

    async def execute(
        self,
        *,
        command: Literal[
            "init",
            "read_plan",
            "read_findings",
            "read_progress",
            "write_finding",
            "update_status",
            "complete_phase",
            "add_error",
            "get_status",
            "mark_step",
            "add_step",
            "review_progress",
            "recite",
            "get_current_step",
            "session_catchup",
        ],
        goal: Optional[str] = None,
        phases: Optional[list[str]] = None,
        current_phase: Optional[int] = None,
        finding: Optional[str] = None,
        category: Optional[str] = "General",
        error: Optional[str] = None,
        attempt: Optional[int] = None,
        resolution: Optional[str] = None,
        step_num: Optional[int] = None,
        step_text: Optional[str] = None,
        **kwargs,
    ):
        """Execute planning command."""

        if command == "init":
            return self._init_plan(goal, phases)
        elif command == "read_plan":
            return self._read_file(self.TASK_PLAN_FILE, "BEFORE making any decision")
        elif command == "read_findings":
            return self._read_file(self.FINDINGS_FILE, "to review discoveries")
        elif command == "read_progress":
            return self._read_file(self.PROGRESS_FILE, "to review session log")
        elif command == "write_finding":
            return self._write_finding(finding, category)
        elif command == "update_status":
            return self._update_status(current_phase)
        elif command == "complete_phase":
            return self._complete_phase(current_phase)
        elif command == "add_error":
            return self._add_error(error, attempt, resolution)
        elif command == "get_status":
            return self._get_status()
        elif command == "mark_step":
            return self._mark_step(step_num)
        elif command == "add_step":
            return self._add_step(step_text)
        elif command == "review_progress":
            return self._review_progress()
        elif command == "recite":
            return self._recite_plan()
        elif command == "get_current_step":
            return self._get_current_step()
        elif command == "get_current_phase":
            return self._get_current_phase()
        elif command == "session_catchup":
            return self._session_catchup()
        else:
            raise ToolError(f"Unknown command: {command}")

    def _init_plan(
        self, goal: Optional[str], phases: Optional[list[str]]
    ) -> ToolResult:
        """Initialize planning files with task plan."""
        if not goal:
            raise ToolError("Parameter 'goal' is required for init command")

        if not phases or len(phases) == 0:
            raise ToolError("Parameter 'phases' is required for init command")

        # ✅ 防止重复初始化：检查文件是否已存在
        if self._file_exists(self.TASK_PLAN_FILE):
            logger.info("⚠️ Planning files already exist, skipping initialization")
            # 读取现有的 plan
            try:
                with self._open_file(self.TASK_PLAN_FILE, "r") as f:
                    existing_content = f.read()

                # 🔍 解析现有计划的 phases 并输出，让前端能正确显示
                phases_pattern = re.compile(r'### Phase (\d+): (.+?)\n')
                phase_matches = phases_pattern.findall(existing_content)

                if phase_matches:
                    # 输出 phases 日志供 proxy.py 解析
                    logger.info("Planning files initialized")
                    logger.info(f"Task Plan: (existing plan)")
                    logger.info(f"Total Phases: {len(phase_matches)}")
                    for phase_num, phase_title in phase_matches:
                        logger.info(f"Phase {phase_num}: {phase_title}")
                    logger.info("✅ Planning phases output complete")

                return ToolResult(
                    output=f"""⚠️ Planning files already initialized!

ℹ️ Existing plan found. To avoid duplicate phases, initialization was skipped.

📋 Current plan:
{'='*60}
{existing_content[:500]}...
{'='*60}

💡 If you want to start fresh, delete {self.TASK_PLAN_FILE} first.
"""
                )
            except Exception as e:
                logger.error(f"Error reading existing plan: {e}")
                # 如果读取失败，继续初始化
                pass

        # Format phases for template with checkbox style
        phases_text = ""
        for i, phase in enumerate(phases, 1):
            phase_title = phase.split(':')[0] if ':' in phase else phase
            phases_text += f"""
### Phase {i}: {phase_title}

**Status:** ⏳ Pending

**Steps:**
- [ ] Step 1: Analyze requirements for {phase_title}
- [ ] Step 2: Implement {phase_title}
- [ ] Step 3: Test and verify {phase_title}

---

"""

        # Calculate progress
        total_phases = len(phases)
        progress = 0

        # Create task plan
        plan_content = self.TASK_PLAN_TEMPLATE.format(
            goal=goal,
            current_phase=1,
            total_phases=total_phases,
            progress=progress,
            phases=phases_text,
        )

        # Write files
        self._write_file(self.TASK_PLAN_FILE, plan_content)
        self._write_file(
            self.FINDINGS_FILE,
            f"# Findings: {goal}\n\n## Session Findings\n\n*No findings yet*\n",
        )
        self._write_file(
            self.PROGRESS_FILE,
            f"# Progress Log: {goal}\n\n## Session Started\n\n**Created:** {self._get_timestamp()}\n**Phases:** {total_phases}\n\n",
        )

        # Output logs for backend to capture phases_init event
        # This will be picked up by _parse_tool_events in proxy.py
        logger.info("Planning files initialized")
        logger.info(f"Task Plan: {goal}")
        logger.info(f"Total Phases: {total_phases}")
        for i, phase in enumerate(phases, 1):
            phase_title = phase.split(':')[0] if ':' in phase else phase
            logger.info(f"Phase {i}: {phase_title}")

        # 添加结束标记，确保后端能捕获到所有phases
        logger.info("✅ Planning phases output complete")

        return ToolResult(
            output=f"""✅ Planning files initialized!

📋 Task Plan: {goal}
📊 Total Phases: {total_phases}

📁 Files created:
- ✅ {self.TASK_PLAN_FILE} - Your roadmap with checkboxes
- ✅ {self.FINDINGS_FILE} - Offload discoveries here
- ✅ {self.PROGRESS_FILE} - Session progress log

⚠️ CRITICAL: Before ANY code change, MUST run: read_plan
💡 TIP: Mark steps complete with: mark_step(step_num=X)
"""
        )

    def _read_file(self, filename: str, reason: str) -> ToolResult:
        """Read a planning file."""
        full_path = self._get_full_path(filename)
        if not os.path.exists(full_path):
            return ToolResult(
                output=f"⚠️ {filename} not found. Run 'init' command first."
            )

        with open(full_path, "r", encoding="utf-8") as f:
            content = f.read()

        return ToolResult(
            output=f"""📖 Reading {filename} {reason}:

{'='*60}
{content}
{'='*60}

✅ File loaded into context. You may now proceed with your decision.
"""
        )

    def _write_finding(self, finding: Optional[str], category: str) -> ToolResult:
        """Offload finding to findings.md (Data Offloading)."""
        if not finding:
            raise ToolError("Parameter 'finding' is required for write_finding command")

        if not self._file_exists(self.FINDINGS_FILE):
            return ToolResult(
                output=f"⚠️ {self.FINDINGS_FILE} not found. Run 'init' command first."
            )

        # Append finding
        with self._open_file(self.FINDINGS_FILE, "a") as f:
            f.write(f"\n## {category}\n\n{finding}\n")

        return ToolResult(
            output=f"""✅ Finding offloaded to {self.FINDINGS_FILE}

📝 Category: {category}
💾 Content saved to disk (not in context)
🔄 Context freed up for reasoning

Result: "Finding saved to {self.FINDINGS_FILE}"
"""
        )

    def _update_status(self, current_phase: Optional[int]) -> ToolResult:
        """Update current phase in task_plan.md."""
        if not current_phase:
            raise ToolError("Parameter 'current_phase' is required for update_status")

        if not os.path.exists(self.TASK_PLAN_FILE):
            return ToolResult(
                output=f"⚠️ {self.TASK_PLAN_FILE} not found. Run 'init' command first."
            )

        # Read and update file
        with open(self.TASK_PLAN_FILE, "r", encoding="utf-8") as f:
            content = f.read()

        # Update current phase
        lines = content.split("\n")
        for i, line in enumerate(lines):
            if line.startswith("## Current Phase"):
                lines[i + 1] = f"Phase {current_phase}"
                break

        # Write back
        with self._open_file(self.TASK_PLAN_FILE, "w") as f:
            f.write("\n".join(lines))

        return ToolResult(
            output=f"""✅ Status updated: Now in Phase {current_phase}

📊 Current phase updated in {self.TASK_PLAN_FILE}
⏰ Time sense updated: Previous phases are "past", this is "now"
"""
        )

    def _complete_phase(self, phase_num: Optional[int]) -> ToolResult:
        """Mark a phase as complete (State Commit)."""
        # ✅ 如果没有提供phase_num，自动推断当前phase
        if not phase_num:
            if not self._file_exists(self.TASK_PLAN_FILE):
                raise ToolError("Cannot auto-detect phase: plan file not found")

            # 从plan文件中读取当前phase
            with self._open_file(self.TASK_PLAN_FILE, "r") as f:
                content = f.read()

            # 查找 "Current Phase" 部分
            current_phase_match = re.search(r'## 📍 Current Phase\s*\*\*Phase (\d+)\*\*', content)
            if current_phase_match:
                phase_num = int(current_phase_match.group(1))
            else:
                raise ToolError("Cannot auto-detect phase: no 'Current Phase' found in plan")

        if not self._file_exists(self.TASK_PLAN_FILE):
            return ToolResult(
                output=f"⚠️ {self.TASK_PLAN_FILE} not found. Run 'init' command first."
            )

        # Read and update file
        with self._open_file(self.TASK_PLAN_FILE, "r") as f:
            content = f.read()

        # ⚠️ 关键检查：确保当前phase的所有steps都已完成
        # 找到当前phase的内容
        phase_pattern = re.compile(r'### Phase (\d+): (.+?)\n')
        phase_matches = list(phase_pattern.finditer(content))

        current_phase_content = ""
        for match in phase_matches:
            p_num = int(match.group(1))
            if p_num == phase_num:
                phase_start = match.end()
                next_match = None
                for m in phase_matches:
                    if m.start() > phase_start:
                        next_match = m
                        break
                current_phase_content = content[phase_start:next_match.start() if next_match else len(content)]
                break

        # 检查是否有未完成的steps
        # Step格式: - [ ] Step 1: XXX
        unchecked_steps = re.findall(r'^- \[ \] Step \d+:', current_phase_content, re.MULTILINE)
        if unchecked_steps:
            # 还有未完成的steps，拒绝完成该phase
            return ToolResult(
                output=f"""⚠️ **CANNOT COMPLETE PHASE {phase_num} - INCOMPLETE WORK**

📋 Phase {phase_num} still has {len(unchecked_steps)} unfinished step(s):

{chr(10).join(f"  - {step}" for step in unchecked_steps[:5])}
{'  ...' if len(unchecked_steps) > 5 else ''}

🎯 **REQUIRED ACTIONS:**
1. Complete ALL steps in this phase first
2. Use `mark_step(step_num=X)` to mark each step as complete
3. Only after ALL steps are done, call `complete_phase` again

❌ DO NOT skip steps or phases. You MUST complete the work before marking the phase as done.
"""
            )

        # 计算总phase数
        total_phases = len(re.findall(r'### Phase \d+:', content))

        # Update phase status from [ ] to [x]
        lines = content.split("\n")
        in_target_phase = False
        for i, line in enumerate(lines):
            if f"### Phase {phase_num}:" in line:
                in_target_phase = True
            elif in_target_phase and "- [ ]" in line:
                lines[i] = line.replace("- [ ]", "- [x]")
                # Also update status line
                for j in range(i, min(i + 5, len(lines))):
                    if "**Status:**" in lines[j]:
                        lines[j] = lines[j].replace("pending", "in_progress").replace(
                            "in_progress", "complete"
                        )
                        break
                break
            elif in_target_phase and "### Phase" in line:
                break

        # ✅ 关键修复：自动更新Current Phase到下一个phase
        next_phase = phase_num + 1
        if next_phase <= total_phases:
            # 更新Current Phase标记 - 正确的做法是找到包含Phase的那一行并替换
            for i, line in enumerate(lines):
                if "## 📍 Current Phase" in line:
                    # 找到下一行（包含Phase X的那一行）
                    if i + 1 < len(lines):
                        lines[i + 1] = f"**Phase {next_phase}**"
                    # 同时更新下一个phase的状态为in_progress
                    for j in range(i + 1, len(lines)):
                        if f"### Phase {next_phase}:" in lines[j]:
                            # 找到下一个phase的状态行并更新
                            for k in range(j, min(j + 5, len(lines))):
                                if "**Status:**" in lines[k]:
                                    lines[k] = lines[k].replace("Pending", "⏳ In Progress").replace(
                                        "⏳ Pending", "⏳ In Progress"
                                    )
                                    break
                            break
                    break
        else:
            # 所有phases都完成了，标记为完成
            for i, line in enumerate(lines):
                if "## 📍 Current Phase" in line:
                    if i + 1 < len(lines):
                        lines[i + 1] = f"**✅ ALL PHASES COMPLETED**"
                    break

        # Write back
        with self._open_file(self.TASK_PLAN_FILE, "w") as f:
            f.write("\n".join(lines))

        # 构建返回消息
        if next_phase <= total_phases:
            next_msg = f"""
✅ Phase {phase_num} marked as COMPLETE

🎉 Phase {phase_num} completed and committed to disk
⏰ Time sense: Phase {phase_num} is now "past"
➡️ Current Phase automatically updated to Phase {next_phase}

💡 Next: Focus on Phase {next_phase} tasks now
"""
        else:
            next_msg = f"""
✅ Phase {phase_num} marked as COMPLETE

🎉🎉🎉 ALL PHASES COMPLETED! 🎉🎉🎉

📊 Total Phases: {total_phases}
✅ All phases completed and committed to disk

💡 Next: Review the final result or terminate the task
"""

        return ToolResult(output=next_msg)

    def _add_error(
        self, error: Optional[str], attempt: Optional[int], resolution: Optional[str]
    ) -> ToolResult:
        """Log error to task plan."""
        if not error:
            raise ToolError("Parameter 'error' is required for add_error")

        if not os.path.exists(self.TASK_PLAN_FILE):
            return ToolResult(
                output=f"⚠️ {self.TASK_PLAN_FILE} not found. Run 'init' command first."
            )

        # Read and update file
        with open(self.TASK_PLAN_FILE, "r", encoding="utf-8") as f:
            content = f.read()

        # Add error to table
        resolution_text = resolution if resolution else "Not resolved yet"

        # === 3-STRIKE ERROR PROTOCOL ===
        # Count how many times this error has occurred
        error_occurrences = content.count(f"| {error} |")
        attempt_text = attempt if attempt is not None else (error_occurrences + 1)

        # Check if this is the 3rd strike - TIME TO ESCALATE
        if attempt_text >= 3:
            logger.error(f"🚨 3-STRIKE PROTOCOL: Error '{error}' failed {attempt_text} times")

            # Still log the error
            error_row = f"| {error} | {attempt_text} | {resolution_text} |"
            lines = content.split("\n")
            for i, line in enumerate(lines):
                if "| None yet |" in line:
                    lines[i] = error_row
                    break
                elif line.startswith("|**|") or line.startswith("|---") or "| Error |" in line:
                    for j in range(i + 1, len(lines)):
                        if lines[j].startswith("## Decisions Made"):
                            lines.insert(j - 1, error_row)
                            break
                    break

            with self._open_file(self.TASK_PLAN_FILE, "w") as f:
                f.write("\n".join(lines))

            # Return escalation message
            return ToolResult(
                output=f"""🚨 **3-STRIKE PROTOCOL TRIGGERED** - {attempt_text} failed attempts

❌ **Error:** {error}
🔄 **Attempts:** {attempt_text}
💡 **Resolution:** {resolution_text}

⚠️ **ACTION REQUIRED:** This error has failed {attempt_text} times with different approaches.
**You MUST escalate this to the user now.**

📋 **Escalation Template:**
```
I've encountered a persistent issue that has blocked progress:

**Problem:** {error}

**What I've tried ({attempt_text} attempts):**
{resolution_text}

**I need your guidance on:** [specific question to user]
```

The error has been logged to {self.TASK_PLAN_FILE}, but further attempts without user input are unlikely to succeed.
"""
            )

        # For 1st or 2nd attempt, provide context-aware guidance
        guidance = ""
        if attempt_text == 1:
            guidance = """
📋 **ATTEMPT 1 - Diagnosis Phase:**
1. Carefully analyze the error message
2. Identify the root cause (not just symptoms)
3. Check for common issues: typos, missing dependencies, incorrect paths
4. Fix and retry
"""
        elif attempt_text == 2:
            guidance = f"""
🔄 **ATTEMPT 2 - Alternative Approach:**
⚠️ The same error occurred twice - the current approach isn't working!

**Try a DIFFERENT approach:**
1. Step back and reassess the strategy
2. Consider alternative methods/tools
3. Check if assumptions were wrong
4. Look for similar examples in documentation
5. If fundamentally blocked, note this in resolution and ask user

**Current error:** {error}
**Previous attempts:** {error_occurrences}
"""

        error_row = f"| {error} | {attempt_text} | {resolution_text} |"

        # Find and update errors table
        lines = content.split("\n")
        for i, line in enumerate(lines):
            if "| None yet |" in line:
                # Replace first "None yet" row
                lines[i] = error_row
                break
            elif line.startswith("|**|") or line.startswith("|---") or "| Error |" in line:
                # Found table header or separator, add after last row
                # Find the last row before "Decisions Made"
                for j in range(i + 1, len(lines)):
                    if lines[j].startswith("## Decisions Made"):
                        lines.insert(j - 1, error_row)
                        break
                break

        # Write back
        with self._open_file(self.TASK_PLAN_FILE, "w") as f:
            f.write("\n".join(lines))

        return ToolResult(
            output=f"""📝 Error logged to {self.TASK_PLAN_FILE}

❌ Error: {error}
🔄 Attempt: {attempt_text}/3
💡 Resolution: {resolution_text}
{guidance}
This prevents repeating the same failure.
⚠️ If this fails again (3rd attempt), you MUST escalate to the user.
"""
        )

    def _get_status(self) -> ToolResult:
        """Get current status summary."""
        if not os.path.exists(self.TASK_PLAN_FILE):
            return ToolResult(output="⚠️ No plan found. Run 'init' command first.")

        # Read just the current phase line
        with open(self.TASK_PLAN_FILE, "r", encoding="utf-8") as f:
            content = f.read()

        lines = content.split("\n")
        for i, line in enumerate(lines):
            if line.startswith("## Current Phase"):
                return ToolResult(
                    output=f"""📍 Current Status:
{line}
{lines[i+1] if i+1 < len(lines) else ""}

📄 Run 'read_plan' for full details
"""
                )

        return ToolResult(output="⚠️ Could not determine current phase")

    def _mark_step(self, step_num: Optional[int]) -> ToolResult:
        """Mark a specific step as complete."""
        if not step_num:
            raise ToolError("Parameter 'step_num' is required for mark_step")

        if not os.path.exists(self.TASK_PLAN_FILE):
            return ToolResult(
                output=f"⚠️ {self.TASK_PLAN_FILE} not found. Run 'init' command first."
            )

        # Read and update file
        with open(self.TASK_PLAN_FILE, "r", encoding="utf-8") as f:
            content = f.read()

        # Find the step_num-th checkbox and mark it
        lines = content.split("\n")
        checkbox_count = 0
        updated = False

        for i, line in enumerate(lines):
            if "- [ ]" in line:
                checkbox_count += 1
                if checkbox_count == step_num:
                    lines[i] = line.replace("- [ ]", "- [x]")
                    updated = True
                    break

        if not updated:
            return ToolResult(
                output=f"⚠️ Could not find step #{step_num}. Total checkboxes found: {checkbox_count}"
            )

        # Write back
        with self._open_file(self.TASK_PLAN_FILE, "w") as f:
            f.write("\n".join(lines))

        # Log to progress file
        self._log_to_progress(f"✅ Step {step_num} marked as complete")

        return ToolResult(
            output=f"""✅ Step {step_num} marked as COMPLETE!

📝 Checkbox updated in {self.TASK_PLAN_FILE}
🎉 Progress updated

💡 Next: Continue with next step or run review_progress to see overall status
"""
        )

    def _add_step(self, step_text: Optional[str]) -> ToolResult:
        """Add a new step to the current phase."""
        if not step_text:
            raise ToolError("Parameter 'step_text' is required for add_step")

        if not os.path.exists(self.TASK_PLAN_FILE):
            return ToolResult(
                output=f"⚠️ {self.TASK_PLAN_FILE} not found. Run 'init' command first."
            )

        # Read file
        with open(self.TASK_PLAN_FILE, "r", encoding="utf-8") as f:
            content = f.read()

        # Find current phase and add step before the separator
        lines = content.split("\n")
        current_phase_num = None

        # Find current phase number
        for i, line in enumerate(lines):
            if "## 📍 Current Phase" in line:
                # Next line should have "Phase X"
                if i + 1 < len(lines):
                    phase_line = lines[i + 1]
                    if "Phase" in phase_line:
                        try:
                            current_phase_num = int(phase_line.split("Phase")[1].strip().strip("*").strip())
                        except:
                            pass
                break

        if not current_phase_num:
            return ToolResult(output="⚠️ Could not determine current phase")

        # Find the current phase section and add step
        in_current_phase = False
        insert_index = -1

        for i, line in enumerate(lines):
            if f"### Phase {current_phase_num}:" in line:
                in_current_phase = True
            elif in_current_phase and line.strip() == "---":
                insert_index = i
                break
            elif in_current_phase and "### Phase" in line:
                insert_index = i
                break

        if insert_index == -1:
            return ToolResult(output="⚠️ Could not find appropriate location to add step")

        # Insert new step
        lines.insert(insert_index, f"- [ ] {step_text}")

        # Write back
        with self._open_file(self.TASK_PLAN_FILE, "w") as f:
            f.write("\n".join(lines))

        # Log to progress file
        self._log_to_progress(f"➕ New step added: {step_text}")

        return ToolResult(
            output=f"""✅ New step added to Phase {current_phase_num}

📝 Step: {step_text}
📍 Added to: Phase {current_phase_num}

💡 Next: Execute the step, then mark it complete with mark_step()
"""
        )

    def _review_progress(self) -> ToolResult:
        """Review overall progress and generate summary."""
        if not os.path.exists(self.TASK_PLAN_FILE):
            return ToolResult(
                output=f"⚠️ {self.TASK_PLAN_FILE} not found. Run 'init' command first."
            )

        # Read file
        with open(self.TASK_PLAN_FILE, "r", encoding="utf-8") as f:
            content = f.read()

        # Count checkboxes
        total_checkboxes = content.count("- [")
        completed_checkboxes = content.count("- [x]")

        # Calculate percentage
        progress_pct = int((completed_checkboxes / total_checkboxes * 100)) if total_checkboxes > 0 else 0

        # Extract current phase
        current_phase = "Unknown"
        for line in content.split("\n"):
            if "## 📍 Current Phase" in line:
                # Get next few lines to find phase info
                idx = content.split("\n").index(line)
                if idx + 1 < len(content.split("\n")):
                    current_phase = content.split("\n")[idx + 1].strip()
                break

        # Generate progress bar
        filled = int(progress_pct / 5)
        bar = "█" * filled + "░" * (20 - filled)

        summary = f"""
📊 PROGRESS REVIEW
{'='*50}

🎯 Overall Progress: {progress_pct}%
[{bar}]

✅ Completed: {completed_checkboxes}/{total_checkboxes} steps
📍 Current Phase: {current_phase}

{'='*50}

📋 NEXT ACTIONS:
"""

        # Find first unchecked step
        lines = content.split("\n")
        checkbox_count = 0
        next_step = None

        for line in lines:
            if "- [ ]" in line:
                checkbox_count += 1
                if not next_step:
                    next_step = line.replace("- [ ]", "").strip()
                    summary += f"\n  → {next_step}\n"

        if not next_step:
            summary += "\n  🎉 All steps completed! Great job!\n"

        summary += f"\n💡 Run 'read_plan' for full details\n"

        # Log review to progress file
        self._log_to_progress(f"📊 Progress reviewed: {progress_pct}% complete")

        return ToolResult(output=summary)

    def _recite_plan(self) -> ToolResult:
        """
        Recitation: 重写todo.md到上下文末尾，锚定注意力。

        这是OpenManus的核心机制：
        1. 读取当前task_plan.md的状态
        2. 生成精简的、聚焦当前状态的recitation
        3. 输出为结构化的summary，注入到上下文末尾
        4. 缓解"lost in the middle"问题，强制模型关注全局目标

        应该在以下时机调用：
        - 每完成一个step之后
        - 每完成一个phase之后
        - 检测到上下文可能漂移时
        """
        if not os.path.exists(self.TASK_PLAN_FILE):
            return ToolResult(
                output=f"⚠️ {self.TASK_PLAN_FILE} not found. Run 'init' command first."
            )

        # 读取当前计划
        with open(self.TASK_PLAN_FILE, "r", encoding="utf-8") as f:
            content = f.read()

        # 解析计划状态
        lines = content.split("\n")

        # 提取目标
        goal = "未找到目标"
        for i, line in enumerate(lines):
            if "## 🎯 Goal" in line:
                if i + 1 < len(lines):
                    goal = lines[i + 1].strip()
                break

        # 提取当前phase
        current_phase = "未知"
        current_phase_num = 1
        for i, line in enumerate(lines):
            if "## 📍 Current Phase" in line:
                if i + 1 < len(lines):
                    phase_line = lines[i + 1].strip()
                    current_phase = phase_line
                    # 尝试提取phase编号
                    try:
                        current_phase_num = int(phase_line.split("Phase")[1].strip().strip("*").strip())
                    except:
                        pass
                break

        # 统计进度
        total_checkboxes = content.count("- [")
        completed_checkboxes = content.count("- [x]")
        progress_pct = int((completed_checkboxes / total_checkboxes * 100)) if total_checkboxes > 0 else 0

        # 提取已完成的phases
        completed_phases = []
        current_phase_steps = []
        upcoming_phases = []

        phase_pattern = re.compile(r'### Phase (\d+): (.+?)\n')
        phase_matches = list(phase_pattern.finditer(content))

        for match in phase_matches:
            phase_num = int(match.group(1))
            phase_title = match.group(2).strip()

            if phase_num < current_phase_num:
                completed_phases.append(f"✅ Phase {phase_num}: {phase_title}")
            elif phase_num == current_phase_num:
                # 提取当前phase的steps
                # 找到这个phase的内容范围
                phase_start = match.end()
                next_match = None
                for m in phase_matches:
                    if m.start() > phase_start:
                        next_match = m
                        break

                phase_content = content[phase_start:next_match.start() if next_match else len(content)]

                # 提取steps
                step_matches = re.findall(r'- \[([ x])\] (.+)', phase_content)
                for status, step_text in step_matches:
                    icon = "✅" if status == 'x' else "⏳"
                    current_phase_steps.append(f"{icon} {step_text}")
            else:
                upcoming_phases.append(f"⏸️  Phase {phase_num}: {phase_title}")

        # 读取findings.md中的关键结论（如果有）
        key_findings = ""
        if self._file_exists(self.FINDINGS_FILE):
            try:
                with self._open_file(self.FINDINGS_FILE, "r") as f:
                    findings_content = f.read()
                # 提取最近的几个findings（限制在500字符内）
                if findings_content.strip():
                    findings_lines = findings_content.split("\n")
                    recent_findings = []
                    for line in findings_lines:
                        if line.startswith("##") and line.strip() != "## Session Findings":
                            # 这是一个finding类别
                            continue
                        elif line.strip() and not line.startswith("#"):
                            recent_findings.append(line.strip())
                            if len("\n".join(recent_findings)) > 400:
                                break

                    if recent_findings:
                        key_findings = "\n💡 KEY FINDINGS:\n" + "\n".join(recent_findings[:5]) + "\n"
            except:
                pass

        # 生成recitation - 聚焦当前状态，锚定注意力
        recitation = f"""
# 🎯 TODO RECITATION - {goal}

## 📍 CURRENT FOCUS
🎯 **NOW:** Phase {current_phase_num} - {current_phase}
📊 Progress: {progress_pct}% ({completed_checkboxes}/{total_checkboxes} steps done)

## ✅ COMPLETED PHASES
{chr(10).join(completed_phases) if completed_phases else "None yet"}

## ⏳ CURRENT PHASE TASKS
{chr(10).join(current_phase_steps[:5]) if current_phase_steps else "No tasks defined"}

## ⏸️  UPCOMING PHASES
{chr(10).join(upcoming_phases[:3]) if upcoming_phases else "None"}
{key_findings}

---
⚠️ **ATTENTION ANCHOR**: Focus on CURRENT PHASE tasks only. Do NOT deviate.
🔄 Use `read_plan` for full details | `review_progress` for status
✅ Planning files initialized
📊 Total Phases: {len(completed_phases) + len(current_phase_steps) > 0 and 1 or 0 + len(upcoming_phases)}
"""

        # 输出recitation到日志（proxy.py会捕获）
        logger.info("🔄 RECITATION: Attention anchor updated")
        logger.info(f"🎯 Current: Phase {current_phase_num} - {progress_pct}% complete")

        return ToolResult(
            output=f"""🔄 **RECITATION COMPLETE** - Attention anchored to current state

📍 NOW: Phase {current_phase_num} ({progress_pct}% complete)
✅ Done: {completed_checkboxes} steps
⏳ Current phase tasks: {len([s for s in current_phase_steps if "⏳" in s])} pending

💡 This recitation is now in your context window.
🎯 Stay focused on current phase tasks. Do NOT deviate.

📖 Use `read_plan` for full details
"""
        )

    def _get_current_step(self) -> ToolResult:
        """
        获取当前应该执行的step。

        返回信息包括：
        - 当前step编号
        - Step描述
        - 建议的工具列表（基于step内容智能推断）
        - 是否为最后一个step

        用于引导Agent专注于当前任务，而不是发散。
        """
        if not os.path.exists(self.TASK_PLAN_FILE):
            return ToolResult(
                output=f"⚠️ {self.TASK_PLAN_FILE} not found. Run 'init' command first."
            )

        # 读取当前计划
        with open(self.TASK_PLAN_FILE, "r", encoding="utf-8") as f:
            content = f.read()

        # 提取当前phase编号
        current_phase_num = 1
        for i, line in enumerate(content.split("\n")):
            if "## 📍 Current Phase" in line:
                if i + 1 < len(content.split("\n")):
                    phase_line = content.split("\n")[i + 1].strip()
                    try:
                        current_phase_num = int(phase_line.split("Phase")[1].strip().strip("*").strip())
                    except:
                        pass
                break

        # 找到当前phase的内容
        phase_pattern = re.compile(r'### Phase (\d+): (.+?)\n')
        phase_matches = list(phase_pattern.finditer(content))

        current_phase_content = ""
        current_phase_title = ""

        for match in phase_matches:
            phase_num = int(match.group(1))
            if phase_num == current_phase_num:
                current_phase_title = match.group(2).strip()
                phase_start = match.end()
                # 找到当前phase的结束位置
                next_match = None
                for m in phase_matches:
                    if m.start() > phase_start:
                        next_match = m
                        break
                current_phase_content = content[phase_start:next_match.start() if next_match else len(content)]
                break

        if not current_phase_content:
            return ToolResult(
                output=f"⚠️ Could not find content for Phase {current_phase_num}"
            )

        # 提取当前phase的所有steps
        step_matches = re.findall(r'- \[([ x])\] Step \d+: (.+)', current_phase_content)

        if not step_matches:
            return ToolResult(
                output=f"⚠️ No steps found in Phase {current_phase_num}: {current_phase_title}"
            )

        # 找到第一个未完成的step
        current_step_num = None
        current_step_text = None
        total_steps = len(step_matches)
        global_step_index = 0

        for i, (status, step_text) in enumerate(step_matches):
            global_step_index += 1
            if status == ' ':  # 未完成
                current_step_num = i + 1  # 当前phase内的step编号
                current_step_text = step_text
                break

        # 如果所有steps都完成了，返回提示
        if current_step_num is None:
            return ToolResult(
                output=f"""🎉 **ALL STEPS COMPLETED** in Phase {current_phase_num}

📋 Phase: {current_phase_title}
✅ Total steps: {total_steps}

🎯 Next action: Run `complete_phase` to finish this phase and move to the next one.
"""
            )

        # 基于step内容推断建议的工具
        suggested_tools = self._infer_tools_for_step(current_step_text)

        # 判断是否为最后一个step
        is_last_step = (current_step_num == total_steps)

        step_info = f"""📍 **CURRENT STEP** - Phase {current_phase_num}: {current_phase_title}

🎯 Step {current_step_num}/{total_steps}: {current_step_text}

📊 Progress: {current_step_num - 1}/{total_steps} steps completed in this phase

🛠️ **SUGGESTED TOOLS:**
{suggested_tools}

{'⚠️ This is the LAST step in this phase. After completion, run `complete_phase`.' if is_last_step else '💡 Complete this step, then continue with the next step.'}

---
🎯 FOCUS: Execute this step NOW. Do NOT deviate to other tasks.
📝 Mark as complete: `mark_step(step_num={global_step_index})`
"""

        # 输出日志
        logger.info(f"📍 CURRENT STEP: Phase {current_phase_num}, Step {current_step_num}/{total_steps}")
        logger.info(f"🎯 Task: {current_step_text}")

        return ToolResult(output=step_info)

    def _get_current_phase(self) -> ToolResult:
        """
        获取当前phase信息 - 明确告诉Agent它在哪里。

        返回信息包括：
        - 当前phase编号和标题
        - 明确强调：只能在这个phase内工作
        - 禁止跳到其他phase

        用于解决Agent混淆当前phase的问题。
        """
        if not os.path.exists(self.TASK_PLAN_FILE):
            return ToolResult(
                output=f"⚠️ {self.TASK_PLAN_FILE} not found. Run 'init' command first."
            )

        # 读取当前计划
        with open(self.TASK_PLAN_FILE, "r", encoding="utf-8") as f:
            content = f.read()

        # 提取当前phase编号
        current_phase_num = 1
        for i, line in enumerate(content.split("\n")):
            if "## 📍 Current Phase" in line:
                if i + 1 < len(content.split("\n")):
                    phase_line = content.split("\n")[i + 1].strip()
                    try:
                        current_phase_num = int(phase_line.split("Phase")[1].strip().strip("*").strip())
                    except:
                        pass
                break

        # 找到当前phase的标题
        phase_pattern = re.compile(r'### Phase (\d+): (.+?)\n')
        phase_matches = list(phase_pattern.finditer(content))

        current_phase_title = "Unknown"
        for match in phase_matches:
            phase_num = int(match.group(1))
            if phase_num == current_phase_num:
                current_phase_title = match.group(2).strip()
                break

        # 计算总phase数
        total_phases = len(phase_matches)

        # 返回明确、简洁的phase信息
        phase_info = f"""📍 **YOU ARE HERE: Phase {current_phase_num}/{total_phases}**

📋 **Phase Title:** {current_phase_title}

⚠️ **CRITICAL REMINDER:**
- You are CURRENTLY in Phase {current_phase_num}
- You MUST ONLY work on Phase {current_phase_num} tasks
- DO NOT skip ahead to Phase {current_phase_num + 1} if exists
- DO NOT go back to previous phases
- Focus EXCLUSIVELY on Phase {current_phase_num}: {current_phase_title}

💡 To see what to do in this phase, run: `get_current_step`
📝 To mark this phase complete, run: `complete_phase`
"""

        # 输出日志
        logger.info(f"📍 CURRENT PHASE: Phase {current_phase_num}/{total_phases} - {current_phase_title}")

        return ToolResult(output=phase_info)

    def _infer_tools_for_step(self, step_text: str) -> str:
        """基于step内容智能推断建议的工具"""
        step_lower = step_text.lower()

        # 工具推断规则（基于关键词）
        tool_suggestions = []

        # 代码编辑相关
        if any(word in step_lower for word in ["create", "write", "edit", "modify", "implement", "code", "file"]):
            tool_suggestions.append("  - str_replace_editor (create/edit files)")

        # Python执行相关
        if any(word in step_lower for word in ["run", "execute", "test", "python", "script"]):
            tool_suggestions.append("  - python_execute (run Python code)")

        # 浏览器相关
        if any(word in step_lower for word in ["browser", "web", "scrape", "navigate"]):
            tool_suggestions.append("  - browser_use_tool (web automation)")

        # 规划相关
        if any(word in step_lower for word in ["plan", "analyze", "research", "design"]):
            tool_suggestions.append("  - planning_with_files (update plan/findings)")

        # 文件读取相关
        if any(word in step_lower for word in ["read", "view", "check", "review"]):
            tool_suggestions.append("  - str_replace_editor (view files)")

        if not tool_suggestions:
            tool_suggestions.append("  - Assess the task and choose appropriate tools")

        return "\n".join(tool_suggestions)

    def _get_timestamp(self) -> str:
        """Get current timestamp."""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def _session_catchup(self) -> ToolResult:
        """
        Session Recovery: 检查是否有未同步的上下文需要恢复。

        基于 othmanadi/planning-with-files 的实现：
        1. 检查planning files的最后修改时间
        2. 与当前session开始时间比较
        3. 如果planning files较旧，说明有未同步的上下文
        4. 生成catchup报告，建议如何恢复
        """
        planning_files_exist = all(
            os.path.exists(f) for f in [
                self.TASK_PLAN_FILE,
                self.FINDINGS_FILE,
                self.PROGRESS_FILE
            ]
        )

        if not planning_files_exist:
            return ToolResult(
                output="""⚠️ No planning files found in current workspace.

This appears to be a fresh start. To begin planning:
1. Run planning_with_files(command="init", goal="your goal", phases=[...])
"""
            )

        # 获取planning files的最后修改时间
        file_mtimes = {}
        for f in [self.TASK_PLAN_FILE, self.FINDINGS_FILE, self.PROGRESS_FILE]:
            if os.path.exists(f):
                file_mtimes[f] = os.path.getmtime(f)

        if not file_mtimes:
            return ToolResult(output="⚠️ Could not access planning files")

        # 找到最旧的planning file修改时间
        oldest_mtime = min(file_mtimes.values())
        oldest_time = datetime.fromtimestamp(oldest_mtime)
        current_time = datetime.now()

        # 计算时间差
        time_diff = (current_time - oldest_time).total_seconds()

        # 如果planning files超过1小时未更新，提示可能需要catchup
        if time_diff > 3600:  # 1小时
            hours_ago = int(time_diff / 3600)

            catchup_report = f"""🔄 **SESSION CATCHUP DETECTED**

Planning files were last updated {hours_ago} hour(s) ago:
- task_plan.md: {datetime.fromtimestamp(file_mtimes.get(self.TASK_PLAN_FILE, 0)).strftime('%Y-%m-%d %H:%M')}
- findings.md: {datetime.fromtimestamp(file_mtimes.get(self.FINDINGS_FILE, 0)).strftime('%Y-%m-%d %H:%M')}
- progress.md: {datetime.fromtimestamp(file_mtimes.get(self.PROGRESS_FILE, 0)).strftime('%Y-%m-%d %H:%M')}

⚠️ This suggests you may have unsynced context from a previous session.

--- RECOMMENDED ACTIONS ---
1. Review current task_plan.md to see where you left off
2. Check progress.md for recent session logs
3. Run get_current_step to see what to do next
4. If needed, run recite to refresh your context

--- OR START FRESH ---
If you want to start a new task, delete the old planning files first.
"""

            logger.info(f"🔄 SESSION CATCHUP: Planning files {hours_ago}h old")
            return ToolResult(output=catchup_report)
        else:
            # Planning files are recent, no catchup needed
            minutes_ago = int(time_diff / 60)
            return ToolResult(
                output=f"""✅ Planning files are up to date (last updated {minutes_ago} minute(s) ago).

Ready to continue with task_plan.md
"""
            )

    def _log_to_progress(self, message: str):
        """Log a message to the progress file."""
        try:
            if not self._file_exists(self.PROGRESS_FILE):
                return

            with self._open_file(self.PROGRESS_FILE, "a") as f:
                timestamp = self._get_timestamp()
                f.write(f"\n**[{timestamp}]** {message}\n")
        except:
            pass  # Don't fail if logging fails

    def _write_file(self, filename: str, content: str):
        """Helper to write file."""
        full_path = self._get_full_path(filename)
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(content)
