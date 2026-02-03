# app/agent/planning_manus_v2_direct.py
"""
PlanningManus V2 - Direct Execution Mode

激进的优化版本：
1. 简单任务直接执行，跳过复杂规划
2. 基于世界模型判断完成，自动终止
3. 减少冗余的工具调用
"""
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime
from pydantic import BaseModel
from enum import Enum
import re

from app.agent.planning_manus import PlanningManus as PlanningManusV1
from app.logger import logger
from app.schema import Message


# ==================== 数据模型 ====================

class ArtifactType(str, Enum):
    FILE = "file"
    API_RESULT = "api_result"


class ArtifactStatus(str, Enum):
    SUCCESS = "success"
    FAILED = "failed"


class Artifact(BaseModel):
    path: str
    type: ArtifactType
    created_at: datetime = None
    status: ArtifactStatus = None

    class Config:
        use_enum_values = True


class ActionRecord(BaseModel):
    """行动记录"""
    tool: str = ""
    reflection: str = ""
    timestamp: datetime = None


class WorldModel(BaseModel):
    """世界模型"""
    artifacts: List[Artifact] = []
    action_history: List[ActionRecord] = []
    current_phase: int = 0
    total_phases: int = 1
    execution_mode: str = "structured"
    user_request: str = ""

    class Config:
        arbitrary_types_allowed = True

    def add_artifact(self, artifact: Artifact):
        for i, a in enumerate(self.artifacts):
            if a.path == artifact.path:
                self.artifacts[i] = artifact
                return
        self.artifacts.append(artifact)

    def has_artifact(self, path: str) -> bool:
        return any(a.path == path for a in self.artifacts)

    def add_action(self, tool: str, reflection: str = ""):
        self.action_history.append(
            ActionRecord(tool=tool, reflection=reflection, timestamp=datetime.now())
        )


# ==================== V2 Direct 实现 ====================

class PlanningManusV2Direct(PlanningManusV1):
    """
    PlanningManus V2 - Direct Execution Mode

    激进的优化版本：
    1. 简单任务直接执行，跳过规划
    2. 基于世界模型自动判断完成
    3. 最小化冗余操作
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # V2 特有的世界模型
        self.world_model = WorldModel()

        # 标志
        self._v2_initialized = False
        self._task_completed = False
        self._target_file = None

        # V2 优化：减少 recitation 频率（从 2 步改为 5 步）
        self._recitation_interval = 5  # V1 默认是 2

    def _get_recitation_interval(self):
        """获取 recitation 触发间隔（V2 可覆盖）"""
        return getattr(self, '_recitation_interval', 2)  # 默认 2，V2 Direct 使用 5

    async def _v2_initialize_if_needed(self):
        """如果需要，初始化 V2 逻辑"""
        if self._v2_initialized:
            return

        # 从第一个 user 消息中提取任务
        for msg in self.messages:
            if msg.role == "user":
                self.world_model.user_request = msg.content
                user_request = msg.content.lower()

                # 提取目标文件名
                self._target_file = self._extract_target_file(user_request)

                # 任务分诊
                if self._target_file and self._is_simple_task(user_request):
                    self.world_model.execution_mode = "direct"
                    self.world_model.total_phases = 1
                    logger.info(f"[V2 Direct] Simple task detected: create {self._target_file}")
                else:
                    self.world_model.execution_mode = "structured"
                    self.world_model.total_phases = 3
                    logger.info(f"[V2 Direct] Structured task detected")

                self._v2_initialized = True
                break

    def _is_simple_task(self, user_request: str) -> bool:
        """判断是否为简单任务"""
        # 简单任务特征：创建单个文件、读取文件等单步操作
        simple_patterns = [
            # 文件创建
            r"create a file named",
            r"创建一个名为",
            r"create.*\.txt",
            r"write.*\.txt",
            r"create.*file",
            # 简单查询
            r"what is in",
            r"read.*file",
            r"check.*file",
            r"view.*file",
            # 简单修改
            r"change.*content",
            r"replace.*in.*file",
            r"update.*file",
        ]

        for pattern in simple_patterns:
            if re.search(pattern, user_request):
                return True
        return False

    def _extract_target_file(self, user_request: str) -> Optional[str]:
        """从用户请求中提取目标文件名"""
        # 匹配引号中的文件名（支持多种扩展名）
        match = re.search(r'["\']([^"\']+\.(?:txt|md|py|js|json|yaml|yml|html|css)[^"\']*)["\']', user_request)
        if match:
            return match.group(1)

        # 匹配 "named xxx" 或 "名为 xxx"
        match = re.search(r'(?:named|名为)\s+["\']?([^"\'\s]+\.(?:txt|md|py|js|json|yaml|yml|html|css))["\']?', user_request)
        if match:
            return match.group(1)

        # 匹配 "file xxx" 或 "文件 xxx"
        match = re.search(r'(?:file|文件)\s+["\']?([^"\'\s]+\.[a-z]+)["\']?', user_request)
        if match:
            return match.group(1)

        return None

    def _is_task_complete(self) -> Tuple[bool, str]:
        """检查任务是否完成（基于世界模型）"""
        if not self._target_file:
            return False, "No target file specified"

        # 检查目标文件是否已创建
        for artifact in self.world_model.artifacts:
            if self._target_file in artifact.path:
                return True, f"Target file {self._target_file} has been created"

        return False, f"Target file {self._target_file} not yet created"

    async def think(self, on_token=None):
        """优化的思考方法 - 简化版"""

        # 初始化 V2
        await self._v2_initialize_if_needed()

        if not self._v2_initialized:
            return await super().think(on_token)

        # === Direct 模式：简单任务快速执行 ===
        if self.world_model.execution_mode == "direct":
            return await self._think_direct(on_token)

        # === Structured 模式：复杂任务使用父类逻辑 ===
        return await super().think(on_token)

    async def _think_direct(self, on_token=None):
        """Direct 模式的思考逻辑 - 快速执行"""

        # 1. 检查任务是否已完成
        is_complete, completion_msg = self._is_task_complete()

        if is_complete:
            # 任务完成，注入终止提示
            logger.info(f"[V2 Direct] Task completed: {completion_msg}")
            context = f"""=== [V2 Direct] Task Completed ===

✅ {completion_msg}

📊 Artifacts created: {len(self.world_model.artifacts)}
🎯 Actions taken: {len(self.world_model.action_history)}

💡 IMPORTANT: Use 'terminate' tool with status='success' to complete the task.

---
"""
            self.messages.append(Message.system_message(context))
            self._task_completed = True

        # 2. 如果刚开始，注入执行提示
        elif len(self.world_model.action_history) == 0:
            logger.info(f"[V2 Direct] Starting task: create {self._target_file}")
            context = f"""=== [V2 Direct] Task Execution ===

📋 Task: {self.world_model.user_request}

🎯 Target: Create file '{self._target_file}' with specified content

⚡ DIRECT MODE - Simple Task Optimization:
- SKIP all planning operations (planning_with_files)
- DO NOT use planning_with_files tool
- Go directly to file creation using str_replace_editor

💡 Action: Use str_replace_editor with 'create' command to create the file.
💡 IMPORTANT: After creating the file, use 'terminate' tool to complete.

---
"""
            self.messages.append(Message.system_message(context))

        # 3. 调用父类 think
        return await super().think(on_token)

    async def execute_tool(self, command):
        """执行工具（带产出物跟踪）"""

        # 记录行动
        if command and command.function:
            tool_name = command.function.name
            self.world_model.add_action(tool=tool_name)

        # === Direct 模式优化 ===
        if self.world_model.execution_mode == "direct":
            # 如果任务已完成，阻止进一步的工具调用（除了 terminate）
            if self._task_completed and tool_name != "terminate":
                logger.warning(f"[V2 Direct] Task completed, blocking tool: {tool_name}")
                return "Task already completed. Use 'terminate' tool to finish."

            # Direct 模式下完全阻止 planning_with_files 调用
            if tool_name == "planning_with_files":
                logger.warning(f"[V2 Direct] Blocking planning_with_files in Direct mode")
                return "[V2 Direct] SIMPLIFIED TASK - No complex planning needed. Please proceed directly to creating the file using str_replace_editor with 'create' command. Skip all planning operations."

        # 执行工具
        result = await super().execute_tool(command)

        # 提取产出物并添加到世界模型
        if command and command.function:
            tool_name = command.function.name

            # 文件操作
            if tool_name in ["str_replace_editor", "Write", "Edit"]:
                import json
                try:
                    args = json.loads(command.function.arguments or "{}")
                    file_path = args.get("file_path") or args.get("path")
                    if file_path:
                        artifact = Artifact(
                            path=file_path,
                            type=ArtifactType.FILE,
                            created_at=datetime.now(),
                            status=ArtifactStatus.SUCCESS
                        )
                        self.world_model.add_artifact(artifact)
                        logger.info(f"[V2 Direct] Added artifact: {file_path}")
                except Exception as e:
                    logger.debug(f"[V2 Direct] Failed to extract artifact: {e}")

        return result
