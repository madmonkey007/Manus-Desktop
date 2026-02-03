# app/agent/planning_manus_v2.py
"""
优化版 Planning Manus v2.0

基于 Manus 设计哲学的核心重构：
1. 世界模型驱动（产出物清单为核心）
2. 分层动态规划（战略-战术-行动）
3. 持续反思与修正（智能错误处理）
4. 任务分诊与策略选择
5. 批量操作优化
"""
from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel
from enum import Enum

from app.agent.manus import Manus
from app.logger import logger
from app.schema import Message


# ==================== 数据模型 ====================

class ArtifactType(str, Enum):
    """产出物类型"""
    FILE = "file"
    API_RESULT = "api_result"
    DEPLOYMENT = "deployment"
    VERIFICATION = "verification"


class ArtifactStatus(str, Enum):
    """产出物状态"""
    SUCCESS = "success"
    FAILED = "failed"
    PENDING = "pending"


class Artifact(BaseModel):
    """产出物"""
    path: str                          # 文件路径或资源ID
    type: ArtifactType                 # 类型
    created_at: datetime = None         # 创建时间
    status: ArtifactStatus = None       # 状态
    metadata: Dict[str, Any] = {}       # 额外信息

    class Config:
        use_enum_values = True


class ActionRecord(BaseModel):
    """行动记录"""
    tool: str                          # 工具名称
    input: Dict[str, Any]              # 输入参数
    output: Any                        # 输出结果
    reflection: str = ""               # 反思结果
    timestamp: datetime = None          # 时间戳


class ExecutionMode(str, Enum):
    """执行模式"""
    DIRECT = "direct"                  # 直接执行：简单任务
    STRUCTURED = "structured"          # 结构化：中等任务
    EXPLORATORY = "exploratory"        # 探索修正：复杂任务


class WorldModel(BaseModel):
    """世界模型 - 以产出物清单为核心"""

    # 战略意图（持久不变）
    strategic_intent: str = ""

    # 产出物清单（核心）
    artifacts: List[Artifact] = []

    # 当前阶段
    current_phase: int = 0
    total_phases: int = 0

    # 行动历史
    action_history: List[ActionRecord] = []

    # 执行模式
    execution_mode: ExecutionMode = ExecutionMode.STRUCTURED

    # 用户请求
    user_request: str = ""

    class Config:
        use_enum_values = True

    def add_artifact(self, artifact: Artifact):
        """添加产出物"""
        # 检查是否已存在
        for i, a in enumerate(self.artifacts):
            if a.path == artifact.path:
                # 更新现有产出物
                self.artifacts[i] = artifact
                logger.debug(f"🔄 Updated artifact: {artifact.path}")
                return

        # 添加新产出物
        self.artifacts.append(artifact)
        logger.info(f"✅ Added artifact: {artifact.path} ({artifact.type})")

    def get_artifact(self, path: str) -> Optional[Artifact]:
        """获取产出物"""
        for artifact in self.artifacts:
            if artifact.path == path:
                return artifact
        return None

    def has_artifact(self, path: str) -> bool:
        """检查产出物是否存在"""
        return self.get_artifact(path) is not None

    def get_successful_artifacts(self) -> List[Artifact]:
        """获取所有成功的产出物"""
        return [a for a in self.artifacts if a.status == ArtifactStatus.SUCCESS]


# ==================== 任务分诊器 ====================

class TaskTriageEngine:
    """任务分诊器 - 评估复杂度并选择执行策略"""

    @staticmethod
    def evaluate(user_request: str) -> ExecutionMode:
        """评估任务并选择执行模式"""

        # 简单启发式规则（可以用 LLM 增强）
        request_lower = user_request.lower()

        # 关键词检测
        simple_keywords = ["写一个", "创建一个文件", "发送一个请求"]
        complex_keywords = ["部署", "集成测试", "完整的项目", "系统"]

        simple_count = sum(1 for kw in simple_keywords if kw in request_lower)
        complex_count = sum(1 for kw in complex_keywords if kw in request_lower)

        # 决策逻辑
        if simple_count > 0 and complex_count == 0:
            return ExecutionMode.DIRECT
        elif complex_count > 0:
            return ExecutionMode.EXPLORATORY
        else:
            return ExecutionMode.STRUCTURED


# ==================== 分层规划器 ====================

class Phase(BaseModel):
    """战术阶段"""
    name: str
    goal: str
    expected_outputs: List[str] = []     # 期望的产出物


class HierarchicalPlanner:
    """分层规划器 - 战略/战术/行动三层结构"""

    # 第一层：战略意图
    strategic_intent: str = ""

    # 第二层：战术分解
    phases: List[Phase] = []

    # 第三层：即时行动（动态生成）
    immediate_action: Optional[str] = None

    def __init__(self, user_request: str, execution_mode: ExecutionMode):
        self.user_request = user_request
        self.execution_mode = execution_mode
        self._initialize_phases()

    def _initialize_phases(self):
        """根据执行模式初始化阶段"""

        if self.execution_mode == ExecutionMode.DIRECT:
            # 直接执行：无需规划
            self.phases = [
                Phase(name="执行", goal=self.user_request, expected_outputs=[])
            ]

        elif self.execution_mode == ExecutionMode.STRUCTURED:
            # 结构化执行：标准三阶段
            self.phases = [
                Phase(name="规划", goal="明确任务目标和技术方案", expected_outputs=["plan.md"]),
                Phase(name="执行", goal="完成核心任务", expected_outputs=[]),
                Phase(name="验证", goal="检查产出物质量", expected_outputs=["verification.md"]),
            ]

        else:  # EXPLORATORY
            # 探索修正：更详细的阶段
            self.phases = [
                Phase(name="分析", goal="深入理解需求和约束", expected_outputs=["analysis.md"]),
                Phase(name="规划", goal="制定详细方案", expected_outputs=["detailed_plan.md"]),
                Phase(name="原型", goal="创建原型或MVP", expected_outputs=[]),
                Phase(name="实现", goal="完整实现功能", expected_outputs=[]),
                Phase(name="测试", goal="全面测试", expected_outputs=["test_report.md"]),
                Phase(name="部署", goal="部署到生产环境", expected_outputs=["deployment_info.md"]),
            ]

        # 设置战略意图
        self.strategic_intent = f"完成用户请求：{self.user_request}"

    def get_current_phase(self, world_model: WorldModel) -> Optional[Phase]:
        """获取当前阶段"""
        if 0 <= world_model.current_phase < len(self.phases):
            return self.phases[world_model.current_phase]
        return None

    def is_phase_complete(self, phase: Phase, world_model: WorldModel) -> bool:
        """判断阶段是否完成（基于产出物）"""

        # 如果没有期望产出物，直接完成
        if not phase.expected_outputs:
            return True

        # 检查所有期望产出物是否已创建
        for output_path in phase.expected_outputs:
            if not world_model.has_artifact(output_path):
                logger.debug(f"❌ Phase incomplete: missing {output_path}")
                return False

        logger.info(f"✅ Phase complete: {phase.name}")
        return True

    def should_advance_phase(self, world_model: WorldModel) -> bool:
        """判断是否应该推进到下一阶段"""

        current_phase = self.get_current_phase(world_model)
        if not current_phase:
            return False

        return self.is_phase_complete(current_phase, world_model)

    def advance_phase(self, world_model: WorldModel):
        """推进到下一阶段"""
        world_model.current_phase += 1
        logger.info(f"🎯 Advanced to Phase {world_model.current_phase}: {self.get_current_phase(world_model).name if self.get_current_phase(world_model) else 'Completed'}")

    def generate_next_action(self, world_model: WorldModel) -> str:
        """生成下一步行动"""

        current_phase = self.get_current_phase(world_model)
        if not current_phase:
            return "所有阶段已完成，请总结成果并终止任务。"

        # 根据阶段和已有产出物，生成行动建议
        if current_phase.expected_outputs:
            # 检查第一个缺失的产出物
            for output in current_phase.expected_outputs:
                if not world_model.has_artifact(output):
                    return f"创建产出物：{output}（{current_phase.name}阶段）"

        return f"推进{current_phase.name}阶段的目标：{current_phase.goal}"


# ==================== 反思与修正模块 ====================

class ReflectionStatus(str, Enum):
    """反思状态"""
    SUCCESS = "success"
    CORRECTION = "correction"
    ALTERNATIVE = "alternative"


class Reflection(BaseModel):
    """反思结果"""
    status: ReflectionStatus
    learning: str = ""
    correction_action: str = ""
    timestamp: datetime = None

    class Config:
        use_enum_values = True


class ReflectionModule:
    """反思与修正模块"""

    def reflect(self, tool: str, input_data: Dict[str, Any], output: Any) -> Reflection:
        """反思行动结果"""

        # 判断工具执行是否成功
        is_success = self._is_success(tool, output)

        if is_success:
            return self._success_reflection(tool, input_data, output)
        else:
            return self._failure_analysis(tool, input_data, output)

    def _is_success(self, tool: str, output: Any) -> bool:
        """判断工具是否执行成功"""

        # 如果 output 是字符串
        if isinstance(output, str):
            # 检查是否有错误标识
            error_indicators = ["Error", "error", "failed", "Failed", "Exception"]
            return not any(indicator in output for indicator in error_indicators)

        # 如果 output 是字典
        if isinstance(output, dict):
            return output.get("status", "success") == "success" or "error" not in output

        # 默认认为成功
        return True

    def _success_reflection(self, tool: str, input_data: Dict[str, Any], output: Any) -> Reflection:
        """成功反思"""
        learning = f"工具 {tool} 执行成功，产出物已创建"

        # 提取文件路径（如果有）
        if isinstance(output, dict) and "path" in output:
            learning += f"：{output['path']}"

        return Reflection(
            status=ReflectionStatus.SUCCESS,
            learning=learning,
            timestamp=datetime.now()
        )

    def _failure_analysis(self, tool: str, input_data: Dict[str, Any], output: Any) -> Reflection:
        """失败分析（RCA）"""

        # 1. 识别问题
        error_message = str(output) if isinstance(output, str) else str(output.get("error", "Unknown error"))

        # 2. 生成假设和修正建议
        if "file" in error_message.lower() or "path" in error_message.lower():
            correction = "检查文件路径是否正确，确保目录存在"
        elif "permission" in error_message.lower():
            correction = "检查文件权限，确保有读写权限"
        elif "network" in error_message.lower() or "connection" in error_message.lower():
            correction = "检查网络连接，确认服务是否可用"
        else:
            correction = f"分析错误：{error_message}，制定相应解决方案"

        return Reflection(
            status=ReflectionStatus.CORRECTION,
            learning=f"工具 {tool} 执行失败",
            correction_action=correction,
            timestamp=datetime.now()
        )


# ==================== 主控制器 ====================

class PlanningManusV2(Manus):
    """
    优化版 Planning Manus v2.0

    核心改进：
    1. 世界模型驱动（产出物清单为核心）
    2. 分层动态规划
    3. 持续反思与修正
    4. 任务分诊与策略选择
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # 世界模型
        self.world_model = WorldModel()

        # 分层规划器
        self.planner = None

        # 反思模块
        self.reflection_module = ReflectionModule()

        # 初始化标志
        self._initialized = False

        # Hooks 支持
        self._pre_tool_use_hooks = []
        self._post_tool_use_hooks = []
        self._stop_hooks = []

    async def initialize(self, user_request: str):
        """初始化智能体"""

        # 1. 任务分诊
        execution_mode = TaskTriageEngine.evaluate(user_request)
        logger.info(f"🎯 Task triage: {execution_mode.value} mode")

        # 2. 初始化世界模型
        self.world_model.user_request = user_request
        self.world_model.execution_mode = execution_mode

        # 3. 初始化分层规划器
        self.planner = HierarchicalPlanner(user_request, execution_mode)
        self.world_model.strategic_intent = self.planner.strategic_intent
        self.world_model.total_phases = len(self.planner.phases)

        logger.info(f"✅ PlanningManusV2 initialized with {len(self.planner.phases)} phases")

        # 4. 记录初始化完成
        self._initialized = True

    async def think(self, on_token=None):
        """
        思考方法（优化版）

        核心改进：
        - 不再频繁读取 plan 文件
        - 基于世界模型生成行动
        - 自动推进阶段
        """
        logger.info(f"[THINK] V2 thinking... initialized={self._initialized}")

        # 如果还未初始化，从历史消息中提取用户请求并初始化
        if not self._initialized:
            # 检查 memory.messages
            messages = self.memory.messages if hasattr(self, 'memory') else []
            logger.info(f"[THINK] Messages count: {len(messages)}")

            if messages:
                # 从最早的 user 消息中提取请求
                for msg in messages:
                    logger.info(f"[THINK] Message: role={msg.role}")
                    if msg.role == "user":
                        logger.info(f"[THINK] Initializing with request: {msg.content[:100]}...")
                        await self.initialize(msg.content)
                        break
            else:
                # 没有消息，跳过初始化
                logger.debug("[THINK] No messages yet, skipping initialization")
                return await super().think(on_token)

        # === 检查 planner 是否存在 ===
        if not self.planner:
            logger.error("[THINK] Planner is None! This should not happen.")
            return await super().think(on_token)

        # === 生成下一步行动 ===
        next_action = self.planner.generate_next_action(self.world_model)

        # 注入到上下文
        self._inject_context(next_action)

        # === 检查是否应该推进阶段 ===
        if self.planner.should_advance_phase(self.world_model):
            self.planner.advance_phase(self.world_model)

        # === 调用父类 think ===
        return await super().think(on_token)

    async def execute_tool(self, command) -> str:
        """执行工具（带反思）"""

        import json

        # 提取工具信息
        tool_name = command.function.name if command.function else ""
        try:
            tool_input = json.loads(command.function.arguments or "{}")
        except:
            tool_input = {}

        # === 执行工具 ===
        result = await super().execute_tool(command)

        # === 反思与修正 ===
        reflection = self.reflection_module.reflect(tool_name, tool_input, result)

        # === 更新世界模型 ===

        # 1. 记录行动
        action_record = ActionRecord(
            tool=tool_name,
            input=tool_input,
            output=str(result)[:1000],  # 限制长度
            reflection=reflection.learning,
            timestamp=datetime.now()
        )
        self.world_model.action_history.append(action_record)

        # 2. 提取产出物
        artifact = self._extract_artifact(tool_name, tool_input, result, reflection)
        if artifact:
            self.world_model.add_artifact(artifact)

        # 3. 如果需要修正，注入建议
        if reflection.status == ReflectionStatus.CORRECTION:
            correction_message = Message.system_message(
                f"⚠️ **行动失败，建议修正：**\n\n{reflection.correction_action}"
            )
            self.messages.append(correction_message)

        return result

    def _extract_artifact(self, tool: str, input_data: Dict, output: Any, reflection: Reflection) -> Optional[Artifact]:
        """从工具执行结果中提取产出物"""

        # 只处理成功的工具调用
        if reflection.status != ReflectionStatus.SUCCESS:
            return None

        # 文件写入工具
        if tool in ["str_replace_editor", "Write", "Edit"]:
            file_path = input_data.get("file_path") or input_data.get("path")
            if file_path:
                return Artifact(
                    path=file_path,
                    type=ArtifactType.FILE,
                    status=ArtifactStatus.SUCCESS,
                    metadata={"tool": tool}
                )

        # 浏览器工具
        if tool == "browser_use_tool":
            return Artifact(
                path=f"browser_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                type=ArtifactType.API_RESULT,
                status=ArtifactStatus.SUCCESS,
                metadata={"tool": tool}
            )

        # 可以根据需要添加更多工具的产出物提取逻辑

        return None

    def _inject_context(self, next_action: str):
        """注入上下文到消息"""

        # 统计信息
        successful_artifacts = len(self.world_model.get_successful_artifacts())
        total_actions = len(self.world_model.action_history)

        context = f"""📍 === 当前任务状态 ===

🎯 战略意图: {self.world_model.strategic_intent}

📊 当前进度:
  - 阶段: {self.world_model.current_phase + 1}/{self.world_model.total_phases}
  - 成功产出物: {successful_artifacts}
  - 已执行行动: {total_actions}

🎯 下一步行动:
{next_action}

---
💡 专注于完成当前阶段的产出物，避免过度思考。
"""

        message = Message.system_message(context)
        self.messages.append(message)

    # ==================== Hooks 支持 ====================

    def register_pre_tool_use_hook(self, hook):
        self._pre_tool_use_hooks.append(hook)

    def register_post_tool_use_hook(self, hook):
        self._post_tool_use_hooks.append(hook)

    def register_stop_hook(self, hook):
        self._stop_hooks.append(hook)

    async def cleanup(self):
        """清理"""
        logger.info("🏁 PlanningManusV2 cleanup...")

        for hook in self._stop_hooks:
            try:
                await hook()
            except Exception as e:
                logger.warning(f"⚠️ Stop hook failed: {e}")

        await super().cleanup()
        logger.info("✅ PlanningManusV2 cleanup complete")
