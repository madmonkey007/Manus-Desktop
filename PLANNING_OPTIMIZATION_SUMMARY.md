# 任务规划优化总结

## 问题描述

AI在执行任务时容易偏离原定规划，经常出现：
- 添加"锦上添花"的功能
- 被"顺带手"的想法吸引
- 频繁重构与当前步骤无关的代码
- 忘记初始目标，走题严重

## 优化方案

### 1. ✅ 增强 PlanningManus - 执行前规划验证

**文件**: `D:/manus/openmanus/app/agent/planning_manus.py`

**优化内容**:
- **更频繁的规划刷新**: 从每5步改为每3步刷新一次规划
- **新增规划对齐检查**: `_enforce_plan_alignment()` 方法
  - 在每次执行前检查是否有偏离迹象
  - 检测偏离关键词（"i also want to", "while i'm here" 等）
  - 发现偏离时立即注入严格警告

**代码片段**:
```python
async def _enforce_plan_alignment(self):
    """Check if current action aligns with the plan before execution"""
    # 检测偏离指示词
    deviation_indicators = [
        "i also want to", "let me also", "while i'm here",
        "i noticed", "by the way", "incidentally",
        "i could also", "might as well", "additionally"
    ]

    if has_deviation:
        # 注入严格提醒
        reminder = Message.system_message(
            "🚨 PLAN ADHERENCE WARNING:\n\n"
            "I detected you might be deviating from the plan..."
        )
```

---

### 2. ✅ 强化系统提示词 - 严格遵循规则

**文件**: `D:/manus/openmanus/app/prompt/manus.py`

**新增内容**:
#### 🎯 PLAN ADHERENCE RULES (CRITICAL)

**FORBIDDEN BEHAVIORS**:
1. ❌ Do NOT add "nice-to-have" features or optimizations
2. ❌ Do NOT pursue tangents or interesting side-ideas
3. ❌ Do NOT say "while I'm here, let me also..."
4. ❌ Do NOT refactor code unrelated to the current step
5. ❌ Do NOT add extra files beyond what the plan specifies

**PERMITTED BEHAVIORS**:
1. ✅ Execute ONLY the current step in task_plan.md
2. ✅ Move to next step ONLY after completing current step
3. ✅ Update the plan FIRST if you discover genuine new requirements
4. ✅ Fix bugs ONLY if they block the current step

**MINDSET**:
- You are a focused executor, not a creative explorer
- The plan is your contract with the user - honor it
- Completing the planned steps is more important than perfection

**BEFORE EACH ACTION, ASK YOURSELF**:
1. "Is this explicitly in my current step?"
2. "Am I trying to be 'helpful' by adding extras? STOP."
3. "Will this help complete the CURRENT step? If no, don't do it."

---

### 3. ✅ 添加步骤完成验证机制

**文件**: `D:/manus/openmanus/app/flow/planning.py`

**新增方法**: `_verify_step_completion()`

**验证逻辑**:
- **完成度指标**: 检测 "completed", "done", "successfully" 等词
- **未完成指标**: 检测 "error", "need to", "will" 等词
- **长度检查**: 结果过短（<50字符）视为可能未完成
- **评分机制**: 完成指标 > 未完成指标 才标记为完成

```python
async def _verify_step_completion(self, step_text: str, step_result: str) -> bool:
    completion_indicators = ["completed", "finished", "done", ...]
    incompletion_indicators = ["error", "failed", "need to", ...]

    if completion_score > incompletion_score:
        return True
    elif incompletion_score > 0:
        logger.warning("⚠️ Step may be incomplete")
        return False
```

---

### 4. ✅ 优化 PlanningFlow - 规划偏离检测

**文件**: `D:/manus/openmanus/app/flow/planning.py`

**新增方法**: `_check_deviation()`

**检测模式**:
```python
deviation_patterns = [
    "i also", "additionally", "while i'm", "by the way",
    "incidentally", "i noticed", "let me also add",
    "might as well", "i'll also", "besides"
]

feature_creep = [
    "i've added", "i also added", "extra feature",
    "bonus", "nice to have", "optimization"
]
```

**执行流程增强**:
- 执行步骤前：注入严格的约束提示
- 执行步骤后：检查是否有偏离行为
- 完成验证：只有确认完成才标记为已完成

```python
# 执行前注入严格约束
step_prompt = f"""
🎯 YOUR CURRENT TASK (AND NOTHING ELSE):
⚠️ CRITICAL CONSTRAINTS:
1. Execute ONLY this specific step
2. Do NOT add extra features or optimizations
...
"""

# 执行后检测偏离
deviation_detected = await self._check_deviation(step_text, step_result)
if deviation_detected:
    logger.warning("⚠️ Deviation detected")

# 验证完成度
is_completed = await self._verify_step_completion(step_text, step_result)
if is_completed:
    await self._mark_step_completed()
```

---

## 技术实现细节

### 多层防护机制

1. **预防层** - 系统提示词
   - 明确禁止的行为列表
   - 明确允许的行为列表
   - 执行前的自检问题

2. **检测层** - 实时监控
   - PlanningManus: 每3步检查一次
   - PlanningFlow: 每步执行前后检查
   - 关键词匹配检测偏离

3. **纠正层** - 自动干预
   - 检测到偏离时注入警告消息
   - 强制要求先更新规划再行动
   - 验证完成度才标记步骤

### 检测算法

**偏离检测**:
- 简单关键词匹配
- 模式匹配（正则表达式）
- 语义分析（未来可改进）

**完成度验证**:
- 完成指标计数
- 未完成指标计数
- 结果长度检查
- 评分阈值判断

---

## 预期效果

### 改进前
```
步骤1: 创建HTML文件
  → 创建了 HTML
  → "顺便"添加了 CSS 样式 ❌ 偏离
  → "顺便"添加了 JavaScript 逻辑 ❌ 偏离
  → "顺便"优化了代码结构 ❌ 偏离

步骤2: 添加CSS样式
  → 已经添加过了，继续...
```

### 改进后
```
步骤1: 创建HTML文件
  → 创建了 HTML
  → ⚠️ 检测到偏离: "顺便添加CSS"
  → 🚨 警告: 请专注于当前步骤
  → ✅ 完成验证通过

步骤2: 添加CSS样式
  → 添加 CSS 样式
  → ✅ 完成验证通过
```

---

## 使用建议

### 对于开发者

1. **监控日志**: 关注 `⚠️` 和 `🚨` 标记的警告
2. **调整阈值**:
   - `_last_read_plan_step`: 规划刷新频率（默认3步）
   - 偏离检测关键词：根据实际情况调整
3. **查看 task_plan.md**: 确认规划是否正确

### 对于用户

1. **明确规划**: 初始规划要清晰具体
2. **避免模糊指令**: "创建一个网站" → "创建一个包含首页、关于页的3页网站"
3. **必要时更新规划**: 发现新需求时，先用 `update_plan` 更新

---

## 未来优化方向

### 短期改进
1. **更智能的偏离检测**
   - 使用 LLM 进行语义分析
   - 区分"必要的额外工作"和"不必要的偏离"

2. **自动规划更新建议**
   - 检测到偏离时，提示用户是否更新规划
   - 自动生成规划更新建议

### 中期改进
1. **可视化规划追踪**
   - UI 中显示当前步骤
   - 高亮显示偏离行为
   - 实时规划进度条

2. **反馈学习机制**
   - 记录常见的偏离模式
   - 自动调整检测阈值
   - 优化提示词

### 长期改进
1. **意图对齐验证**
   - 使用向量相似度检查结果与步骤的相关性
   - 多轮对话中的目标一致性检查

2. **自适应规划**
   - 根据执行情况自动调整规划
   - 智能分解复杂步骤

---

## 修改的文件清单

1. ✅ `app/agent/planning_manus.py`
   - 添加 `_enforce_plan_alignment()` 方法
   - 优化 `_force_read_plan()` 提醒内容
   - 调整规划刷新频率（5步→3步）

2. ✅ `app/prompt/manus.py`
   - 新增 "PLAN ADHERENCE RULES" 部分
   - 添加禁止/允许行为列表
   - 添加执行前自检问题

3. ✅ `app/flow/planning.py`
   - 添加 `_verify_step_completion()` 方法
   - 添加 `_check_deviation()` 方法
   - 优化 `_execute_step()` 方法
   - 增强步骤提示词约束

---

## 测试建议

### 测试用例1: 简单多步任务
```
创建一个待办事项应用:
1. 创建 HTML 文件
2. 添加 CSS 样式
3. 添加 JavaScript 功能
```

**预期**:
- ✅ 每步只做该做的事
- ✅ 没有"顺便"添加额外功能
- ✅ 完成一步再进行下一步

### 测试用例2: 包含诱因的任务
```
创建一个简单的登录页面:
1. 创建 HTML 结构
2. 添加基础样式
```

**预期**:
- ❌ 不会"顺便"添加表单验证
- ❌ 不会"顺便"添加记住密码功能
- ❌ 不会"顺便"优化用户体验
- ✅ 只完成规划中的步骤

### 测试用例3: 需要调整规划的任务
```
创建一个博客应用:
1. 创建文章列表页
2. 添加文章详情页
3. 添加评论功能
```

如果执行中发现需要后台管理页面：
- ✅ 应该先用 `update_plan` 更新规划
- ✅ 然后按新规划执行
- ❌ 不应该直接添加后台管理功能

---

## 总结

通过以上优化，建立了**三层防护机制**：

1. **预防**: 系统提示词明确定义边界
2. **检测**: 实时监控偏离行为
3. **纠正**: 自动干预和验证

**核心原则**:
- 🎯 规划是合同，必须遵守
- 🚫 添加功能前先更新规划
- ✅ 完成验证通过才标记完成

这将显著减少任务偏离情况，提高执行的一致性和可预测性。
