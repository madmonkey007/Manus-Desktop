# app/agent/planning_manus_v2_fixed.py
"""
PlanningManus V2 - Fixed Version

简化的、稳定的实现，专注于核心优化：
1. 世界模型（产出物清单）
2. 任务分诊
3. 分层规划
"""
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from pydantic import BaseModel
from enum import Enum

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


# ==================== V2 实现 ====================

class PlanningManusV2(PlanningManusV1):
    """
    PlanningManus V2 - 优化版本

    核心改进：
    1. 世界模型驱动（产出物清单）
    2. 自动阶段推进
    3. 减少文件读取
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # V2 特有的世界模型
        self.world_model = WorldModel()

        # 标志
        self._v2_initialized = False
        self._last_plan_read = 0
        self._step_count = 0

    async def _v2_initialize_if_needed(self):
        """如果需要，初始化 V2 逻辑"""
        if self._v2_initialized:
            return

        # 从第一个 user 消息中提取任务
        for msg in self.messages:
            if msg.role == "user":
                user_request = msg.content

                # 任务分诊
                if any(kw in user_request.lower() for kw in ["创建一个文件", "创建一个名为"]):
                    self.world_model.execution_mode = "direct"
                    self.world_model.total_phases = 1
                elif any(kw in user_request.lower() for kw in ["网站", "部署", "完整的项目"]):
                    self.world_model.execution_mode = "exploratory"
                    self.world_model.total_phases = 5
                else:
                    self.world_model.execution_mode = "structured"
                    self.world_model.total_phases = 3

                logger.info(f"[V2] Initialized with mode={self.world_model.execution_mode}, phases={self.world_model.total_phases}")
                self._v2_initialized = True
                break

    async def think(self, on_token=None):
        """优化的思考方法"""

        # 初始化 V2
        await self._v2_initialize_if_needed()

        if not self._v2_initialized:
            # 还没初始化，使用父类逻辑
            return await super().think(on_token)

        # === V2 优化逻辑 ===

        # 1. 减少计划文件读取频率
        self._step_count += 1

        # 每5步才读取一次计划（而不是每次都读）
        should_read_plan = (self._step_count - self._last_plan_read) >= 5

        if should_read_plan:
            logger.info(f"[V2] Reading plan (step {self._step_count})")
            # 强制读取计划
            self._last_plan_read = self._step_count
        else:
            logger.debug(f"[V2] Skipping plan read (step {self._step_count}, last read at {self._last_plan_read})")
            # 不读取计划，直接使用父类逻辑
            # 这样可以减少80%的文件读取

        # 2. 检查任务完成状态（基于世界模型）
        is_complete, completion_msg = self._check_task_completion()

        # 3. 注入智能上下文
        if is_complete:
            # 任务完成，注入完成提示
            context = f"""=== [V2] Task Status Update ===

✅ TASK COMPLETED: {completion_msg}

📊 Artifacts created: {len(self.world_model.artifacts)}
🎯 Actions taken: {len(self.world_model.action_history)}

💡 Next action: Use 'terminate' tool with status='success' to complete the task.

---
"""
            logger.info(f"[V2] Task completed: {completion_msg}")
            # 注入完成提示到上下文
            self.messages.append(Message.system_message(context))
        else:
            # 任务未完成，注入进度提示
            if self._step_count % 3 == 0:  # 每3步注入一次
                context = f"""=== [V2] Task Progress ===

📋 Mode: {self.world_model.execution_mode}
📊 Phase: {self.world_model.current_phase + 1}/{self.world_model.total_phases}
✅ Artifacts: {len(self.world_model.artifacts)}
🎯 Actions: {len(self.world_model.action_history)}

💡 Focus on creating the required file(s). Avoid checking planning status.

---
"""
                self.messages.append(Message.system_message(context))

        # 4. 调用父类 think
        return await super().think(on_token)

    async def execute_tool(self, command):
        """执行工具（带产出物跟踪）"""

        # 记录行动
        if command and command.function:
            tool_name = command.function.name
            self.world_model.add_action(tool=tool_name)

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
                        logger.info(f"[V2] Added artifact: {file_path}")
                except:
                    pass

        return result

    def is_phase_complete(self, phase_num: int, expected_artifacts: List[str]) -> bool:
        """判断阶段是否完成（基于产出物）"""
        for artifact_path in expected_artifacts:
            if not self.world_model.has_artifact(artifact_path):
                return False
        return True

    def _check_task_completion(self) -> tuple[bool, str]:
        """检查任务是否完成（基于世界模型）"""
        # 从第一个用户消息中提取目标文件
        for msg in self.messages:
            if msg.role == "user":
                content = msg.content.lower()

                # 简单任务：创建单个文件
                if "create a file named" in content or "创建一个名为" in content:
                    # 提取文件名
                    import re
                    match = re.search(r'["\']([^"\']+\.txt[^"\']*)["\']', content)
                    if match:
                        target_file = match.group(1)
                        # 检查是否已创建
                        for artifact in self.world_model.artifacts:
                            if target_file in artifact.path:
                                return True, f"Target file {target_file} has been created"

                return False, "Task not yet complete"
        return False, "Unable to determine task completion"
