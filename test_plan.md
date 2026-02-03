# PlanningManus 新功能测试计划

## 测试目标

验证以下新功能是否正常工作：

1. **Recitation 机制** - 每2步重写todo.md到上下文末尾
2. **Current Step 注入** - 每次think()时注入当前step
3. **2-Action Rule** - 每2次view操作后提醒保存findings
4. **3-Strike Error Protocol** - 失败3次后升级到用户
5. **Auto Step Completion** - 工具成功后自动mark_step
6. **Hooks 机制** - PreToolUse/PostToolUse/Stop hooks

## 测试任务

### 任务1：简单Python脚本创建

**描述：** 创建一个简单的Python待办事项管理脚本

**期望行为：**
1. Agent 自动初始化 planning (task_plan.md)
2. 创建 phases（规划、实现、测试）
3. 每执行2步触发 recitation（查看日志：🔄 RECITATION TRIGGER）
4. 工具成功后自动标记 step 完成
5. 最后调用 cleanup 时触发 stop hooks

**如何验证：**
- 访问 http://localhost:8001/ui
- 输入任务："创建一个简单的Python待办事项管理脚本，可以添加、删除、列出待办事项"
- 观察日志中的关键标记：
  - `🔄 RECITATION TRIGGER` (每2步)
  - `🎯 AUTO-MARK` (工具成功后)
  - `💾 2-ACTION RULE` (每2次view操作)
  - `✅ Planning files initialized`

### 任务2：测试 2-Action Rule

**描述：** 测试多次view操作是否会触发提醒

**期望行为：**
- 执行2次 Read 操作后，应该看到 `💾 2-ACTION RULE` 日志
- Agent 应该提醒保存 findings 到 findings.md

### 任务3：测试 3-Strike Protocol

**描述：** 测试错误处理升级机制

**期望行为：**
- 故意创建一个会产生错误的任务
- 第1次错误：诊断并修复
- 第2次错误：尝试不同方法
- 第3次错误：🚨 3-STRIKE PROTOCOL 触发，升级到用户

## 验证清单

### 前端验证
- [ ] UI 正常显示
- [ ] Phases 进度条显示
- [ ] Step 完成状态更新
- [ ] 实时日志流

### 后端验证
- [ ] PlanningManus agent 正常初始化
- [ ] task_plan.md 文件创建
- [ ] findings.md 文件创建
- [ ] progress.md 文件创建
- [ ] 日志中出现新功能标记

### 日志标记检查
- [ ] `🔄 RECITATION TRIGGER`
- [ ] `📍 === IMMEDIATE TASK`
- [ ] `💾 2-ACTION RULE`
- [ ] `🎯 AUTO-MARK`
- [ ] `🚨 3-STRIKE PROTOCOL` (如果有错误)
- [ ] `✅ Current step injected`

## 启动测试

1. 打开浏览器访问: http://localhost:8001/ui
2. 输入测试任务
3. 观察 agent 执行过程
4. 检查 workspace 目录中的 planning 文件
5. 查看日志中的功能触发标记

## 预期文件结构

执行后应该在 workspace/<session_id>/ 目录下看到：

```
workspace/
└── <session_id>/
    ├── task_plan.md       # 主计划文件
    ├── findings.md        # 发现和成果
    ├── progress.md        # 进度跟踪
    └── todo.py            # 创建的文件
```
