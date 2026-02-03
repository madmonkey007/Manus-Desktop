# 任务规划追踪系统使用指南

## 概述

这是一个基于Markdown文件的任务规划追踪系统，让AI可以：
1. **持久化规划**：将规划保存到 `task_plan.md`
2. **实时更新**：完成步骤后自动更新checkbox状态
3. **定期回顾**：每隔几轮自动回顾进度
4. **防止偏离**：强制AI专注于当前步骤

---

## 快速开始

### 1. 初始化规划

```python
planning_with_files(
    command="init",
    goal="创建一个待办事项Web应用",
    phases=[
        "Phase 1: 设计数据结构",
        "Phase 2: 实现后端API",
        "Phase 3: 创建前端界面",
        "Phase 4: 测试和部署"
    ]
)
```

**生成的文件**：
- `task_plan.md` - 规划文件（含checkbox）
- `findings.md` - 发现和决策记录
- `progress.md` - 执行日志

---

## 核心命令

### 📋 初始化规划

```python
planning_with_files(
    command="init",
    goal="你的任务目标",
    phases=[
        "阶段1: 描述",
        "阶段2: 描述",
        "阶段3: 描述"
    ]
)
```

### 📖 读取规划（**每次行动前必须执行**）

```python
planning_with_files(command="read_plan")
```

**为什么必须？**
- 刷新目标到注意力窗口
- 防止忘记初始规划
- 查看当前步骤

### ✅ 标记步骤完成

```python
# 完成第1个checkbox
planning_with_files(command="mark_step", step_num=1)

# 完成第2个checkbox
planning_with_files(command="mark_step", step_num=2)
```

**效果**：
```diff
- [ ] Step 1: 创建HTML文件
+ [x] Step 1: 创建HTML文件
- [ ] Step 2: 添加CSS样式
```

### ➕ 添加新步骤

```python
planning_with_files(
    command="add_step",
    step_text="添加用户认证功能"
)
```

**效果**：在当前阶段末尾添加新步骤

### 📊 回顾进度

```python
planning_with_files(command="review_progress")
```

**输出示例**：
```
📊 PROGRESS REVIEW
==================================================

🎯 Overall Progress: 33%
[███████████░░░░░░░░░░]

✅ Completed: 4/12 steps
📍 Current Phase: **Phase 1**

==================================================

📋 NEXT ACTIONS:
  → Step 5: Implement user authentication
```

---

## 完整工作流程

### 场景：创建待办事项应用

```python
# 1. 初始化规划
planning_with_files(
    command="init",
    goal="创建待办事项Web应用",
    phases=[
        "Phase 1: 创建HTML结构",
        "Phase 2: 添加CSS样式",
        "Phase 3: 实现JavaScript功能"
    ]
)

# 2. 读取规划（每次行动前！）
planning_with_files(command="read_plan")

# 3. 创建HTML文件
file_editor.create(filename="index.html", content="...")

# 4. 标记步骤1完成
planning_with_files(command="mark_step", step_num=1)

# 5. 添加CSS
file_editor.create(filename="styles.css", content="...")

# 6. 标记步骤2完成
planning_with_files(command="mark_step", step_num=2)

# 7. 回顾进度
planning_with_files(command="review_progress")
```

---

## task_plan.md 结构示例

```markdown
# Task Plan: 创建待办事项Web应用

## 🎯 Goal
创建待办事项Web应用

## 📍 Current Phase
**Phase 1**

## 📋 Execution Plan

### Phase 1: 创建HTML结构

**Status:** ⏳ Pending

**Steps:**
- [x] Step 1: 分析需求
- [x] Step 2: 创建HTML骨架
- [ ] Step 3: 添加表单元素
- [ ] Step 4: 添加列表容器

---

### Phase 2: 添加CSS样式

**Status:** ⏳ Pending

**Steps:**
- [ ] Step 1: 设计布局
- [ ] Step 2: 添加颜色
- [ ] Step 3: 响应式设计

---

### Phase 3: 实现JavaScript功能

**Status:** ⏳ Pending

**Steps:**
- [ ] Step 1: 实现添加功能
- [ ] Step 2: 实现删除功能
- [ ] Step 3: 实现编辑功能

---

## 📊 Progress Summary
- **Total Phases:** 3
- **Current Phase:** 1
- **Overall Progress:** 17%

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
```

---

## 最佳实践

### ✅ 推荐做法

1. **每3步读取一次规划**
   ```python
   # 执行几个操作后
   planning_with_files(command="read_plan")
   ```

2. **完成步骤立即标记**
   ```python
   # 完成某项工作后
   planning_with_files(command="mark_step", step_num=5)
   ```

3. **定期回顾进度**
   ```python
   # 每完成一个阶段
   planning_with_files(command="review_progress")
   ```

4. **记录重要发现**
   ```python
   planning_with_files(
       command="write_finding",
       finding="发现使用LocalStorage比Cookie更适合",
       category="Technical Decision"
   )
   ```

### ❌ 避免做法

1. ❌ 不要跳过 `read_plan`
2. ❌ 不要忘记标记完成的步骤
3. ❌ 不要随意修改 `task_plan.md`（使用工具命令）
4. ❌ 不要添加"顺便"的步骤（先更新规划！）

---

## 与 PlanningManus 配合

PlanningManus 会自动：
- 每3步强制调用 `read_plan()`
- 检测偏离行为并警告
- 验证步骤完成度

```python
# 在 Manus 提示词中
SYSTEM_PROMPT = """
For complex tasks, you MUST use planning_with_files:

1. Start: planning_with_files(command="init", ...)
2. Before decisions: planning_with_files(command="read_plan")
3. Complete step: planning_with_files(command="mark_step", ...)
4. Review: planning_with_files(command="review_progress")
"""
```

---

## 常见使用场景

### 场景1：创建Web应用

```python
# 初始化
planning_with_files(
    command="init",
    goal="创建博客系统",
    phases=["设计数据库", "实现后端", "创建前端", "部署"]
)

# 执行...
planning_with_files(command="read_plan")
# 创建数据库schema
planning_with_files(command="mark_step", step_num=1)

# 3步后自动回顾
planning_with_files(command="read_plan")  # 强制
```

### 场景2：数据分析项目

```python
planning_with_files(
    command="init",
    goal="分析销售数据",
    phases=["数据清洗", "探索性分析", "可视化", "报告"]
)

# 记录发现
planning_with_files(
    command="write_finding",
    finding="周末销售额比工作日高30%",
    category="Insight"
)
```

### 场景3：多步骤重构

```python
planning_with_files(
    command="init",
    goal="重构用户认证模块",
    phases=["分析现有代码", "设计新架构", "实现", "测试"]
)

# 添加额外步骤
planning_with_files(
    command="add_step",
    step_text="添加单元测试"
)
```

---

## 进阶功能

### 自动回顾机制

在 `PlanningManus` 中配置：

```python
# 每3步自动回顾
self._last_read_plan_step += 1
if self._last_read_plan_step >= 3:
    await self._force_read_plan()
    self._last_read_plan_step = 0
```

### 状态持久化

所有状态保存在：
- `task_plan.md` - 规划和进度
- `findings.md` - 发现和决策
- `progress.md` - 时间戳日志

即使上下文丢失，只需：
```python
planning_with_files(command="read_plan")
```

就能恢复全部进度！

---

## 故障排查

### Q: checkbox没有更新？
A: 检查 `step_num` 是否正确，从1开始计数

### Q: 找不到规划文件？
A: 先运行 `init` 命令创建文件

### Q: 如何查看完整规划？
A: 运行 `read_plan` 或直接打开 `task_plan.md`

### Q: 如何重置规划？
A: 删除 `task_plan.md`, `findings.md`, `progress.md`，然后重新 `init`

---

## 文件说明

### task_plan.md
主规划文件，包含：
- 目标描述
- 阶段划分
- 步骤清单（checkbox）
- 进度百分比
- 错误记录

### findings.md
发现记录文件，用于：
- 保存技术发现
- 记录设计决策
- 存储中间结果
- 减轻上下文负担

### progress.md
执行日志文件，记录：
- 时间戳
- 步骤完成
- 进度回顾
- 重要事件

---

## 总结

这个系统的核心价值：

1. **持久化**：规划不随上下文丢失
2. **可视化**：checkbox清晰显示进度
3. **防偏离**：强制专注于当前步骤
4. **可追溯**：完整的历史记录

**使用口诀**：
- 初始化 → 读规划 → 执行步骤 → 标记完成 → 循环
- 每3步读一次 → 发现记录到findings → 完成后review

开始使用吧！🚀
