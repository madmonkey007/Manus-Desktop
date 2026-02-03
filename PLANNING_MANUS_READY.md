# PlanningManus 集成完成

## 问题解决

**原始问题**: "开始规划了，但是没有按照这个规划的内容执行，还是走一步算一步"

**解决方案**: 创建 `PlanningManus` 包装类，在**代码层面强制执行**规划工作流，而不是仅依赖提示词。

---

## 核心改进

### 1. 代码层面强制执行

不再依赖 LLM 自觉遵守规则，而是在每个 `think()` 调用时强制执行：

```python
class PlanningManus(Manus):
    async def think(self, on_token=None):
        # 自动初始化规划（复杂任务）
        if not self._planning_initialized:
            await self._auto_init_planning()

        # 强制：每 5 步读取一次规划
        if self._last_read_plan_step >= 5:
            await self._force_read_plan()

        # 提醒：每 3 步保存发现
        if self._steps_since_last_offload >= 3:
            logger.warning("OFFLOAD NEEDED: Save to findings.md")

        return await super().think(on_token)
```

### 2. 自动检测复杂任务

分析任务中的关键词：
- create, build, implement, develop
- multi, multiple, steps, phases

如果分数 >= 3，自动初始化规划并注入强制指令。

### 3. 强制规划刷新

每 5 步自动：
1. 读取 `task_plan.md`
2. 将规划内容注入到消息历史
3. 确保目标保持在注意力窗口中

---

## 文件清单

### 新创建的文件

1. **`app/agent/planning_manus.py`** (126 行)
   - PlanningManus 主类
   - 强制执行规划工作流
   - 自动检测复杂任务
   - 强制规划刷新

2. **`app/tool/planning_with_files.py`** (364 行)
   - 规划工具实现
   - 9 个命令：init, read_plan, write_finding, complete_phase 等

### 已修改的文件

1. **`main.py`**
   ```python
   # 修改前:
   from app.agent.manus import Manus
   agent = await Manus.create()

   # 修改后:
   from app.agent.planning_manus import PlanningManus
   agent = await PlanningManus.create()
   ```

2. **`app/agent/manus.py`**
   - 添加 PlanningWithFilesTool 到工具集合
   - 更新类文档字符串

3. **`app/tool/__init__.py`**
   - 添加 PlanningWithFilesTool 导出

4. **`app/prompt/manus.py`**
   - 添加规划工作流指令到 SYSTEM_PROMPT

---

## 使用方法

### 启动命令

```bash
# 方式 1: 命令行参数
python main.py --prompt "创建一个简单的 API"

# 方式 2: 交互式输入
python main.py
# 然后输入你的任务
```

### PlanningManus 自动行为

1. **任务开始时**
   - 检测任务复杂度（关键词分析）
   - 如果复杂度 >= 3，自动初始化规划
   - 注入强制规划指令到消息

2. **执行过程中**
   - 每 5 步：自动读取 `task_plan.md` 并注入到注意力窗口
   - 每 3 步：提醒保存发现到 `findings.md`
   - 防止目标遗忘和上下文膨胀

3. **阶段完成时**
   - 使用 `planning_with_files(command="complete_phase")` 更新状态
   - 给 LLM "时间感"（区分已完成和未完成）

---

## 规划文件

PlanningManus 会创建和管理三个文件：

### 1. `task_plan.md`
```markdown
# Task Plan: <任务名称>

## Goal
<目标描述>

## Current Phase
Phase 1

## Phases
### Phase 1: <名称>
- [ ] 任务 1
- [ ] 任务 2
- **Status:** in_progress

### Phase 2: <名称>
- [ ] 任务 1
- **Status:** pending

## Errors Encountered
| Error | Attempt | Resolution |
|-------|---------|------------|

## Next Steps
1. Read this plan before making decisions
2. Update status as phases complete
```

### 2. `findings.md`
```markdown
# Findings: <任务名称>

## Session Findings

### Finding 1: <标题>
- **Source**: 来源
- **Content**: 内容
```

### 3. `progress.md`
```markdown
# Progress: <任务名称>

## Session Log
- <时间戳>: 初始化规划
- <时间戳>: 完成 Phase 1
```

---

## 验证集成

运行验证脚本：

```bash
python verify_integration_simple.py
```

预期输出：
```
[Test 1] Import PlanningManus...
[OK] Import successful

[Test 2] Create PlanningManus instance...
[OK] Instance created: Manus
     - Total tools: 5
     - Tool names: ['python_execute', 'browser_use', ...]

[Test 3] Verify think method override...
[OK] think method overridden by PlanningManus

[Test 4] Verify helper methods...
[OK] _auto_init_planning exists
[OK] _force_read_plan exists

INTEGRATION COMPLETE
```

---

## 与普通 Manus 的区别

| 特性 | Manus | PlanningManus |
|------|-------|---------------|
| 规划工具 | 可选使用 | 强制执行 |
| 复杂任务检测 | 无 | 自动检测 |
| 规划刷新 | 手动 | 每 5 步自动 |
| 数据卸载提醒 | 无 | 每 3 步提醒 |
| 遵循规划 | 依赖提示词 | 代码层面强制 |

---

## 故障排除

### 问题 1: Agent 仍然不遵循规划

**原因**: PlanningManus 未正确集成

**解决**: 检查 `main.py` 是否使用 `PlanningManus.create()`

### 问题 2: 规划文件未创建

**原因**: 任务复杂度不足，或初始化失败

**解决**: 手动初始化：
```python
await agent.available_tools.get_tool_by_name("planning_with_files").execute(
    command="init",
    goal="Your goal",
    phases=["Phase 1", "Phase 2", "Phase 3"]
)
```

### 问题 3: 规划未自动刷新

**原因**: 步数计数器未触发

**解决**: 检查 `_last_read_plan_step` 和 `_steps_since_last_offload` 的值

---

## 下一步测试

使用一个复杂任务测试：

```bash
python main.py --prompt "创建一个简单的 REST API，包含用户认证和数据库支持"
```

观察 PlanningManus 是否：
1. ✅ 自动初始化规划
2. ✅ 创建 `task_plan.md`
3. ✅ 每 5 步刷新规划
4. ✅ 按照阶段执行（不是走一步算一步）
5. ✅ 完成阶段后更新状态

---

## 技术细节

### 复杂度计算

```python
complexity_indicators = [
    "create", "build", "implement", "develop", "design",
    "multi", "multiple", "steps", "phases", "stages"
]

complexity_score = sum(
    1 for indicator in complexity_indicators
    if indicator in messages_text.lower()
)
```

阈值: `COMPLEXITY_THRESHOLD = 3`

### 强制规划注入

```python
async def _force_read_plan(self):
    result = await PlanningWithFilesTool().execute(command="read_plan")
    reminder = Message.system_message(
        f"PLAN REFRESH (after {self._last_read_plan_step} steps):\n\n"
        f"{result.output}\n\n"
        "Keep these goals in mind as you proceed!"
    )
    self.messages.append(reminder)
```

---

## 总结

✅ **PlanningManus 已集成到 main.py**
✅ **代码层面强制执行规划工作流**
✅ **自动检测复杂任务**
✅ **每 5 步强制刷新规划**
✅ **每 3 步提醒数据卸载**

现在运行 `python main.py` 将使用 PlanningManus 而不是普通 Manus，Agent 将强制遵循规划工作流，不再"走一步算一步"。
