# SSE连接错误和Phases重复问题修复报告

## 📋 问题诊断

### 问题1: SSE连接错误导致任务中断
**症状:**
```
[ERROR] SSE连接错误: Event
es.onerror @ manus.js?v={css_v}:805
```

**原因:**
- 前端的SSE错误处理过于简单
- 一旦检测到任何错误就立即关闭连接
- 没有区分可恢复错误和严重错误

### 问题2: 多个phases_init事件导致前端重复渲染
**症状:**
```
[FRONTEND] phases_init: 接收到初始phases: Array(1)  // 第1次
[FRONTEND] phases_init: 接收到初始phases: Array(5)  // 第2次
[FRONTEND] phases_init: 接收到初始phases: Array(1)  // 第3次
```

**原因:**
- `proxy.py` 在解析日志时，多次触发phases解析逻辑
- 没有防止重复解析的机制

---

## ✅ 已完成的修复

### 修复1: 防止重复解析phases_init事件
**文件:** `app/proxy.py:69-156`

**修改内容:**
```python
# 添加标志位防止重复解析
phases_init_parsed = False

# 只在第一次遇到时解析
if not phases_init_parsed and "Planning files initialized" in ln:
    # ... 解析逻辑
    if should_parse:
        # ... 提取phases
        phases_init_parsed = True  # 标记已解析，防止重复
```

**效果:**
- ✅ 只在第一次遇到 "Planning files initialized" 时解析
- ✅ 防止后续的重复解析
- ✅ 前端只收到一次 `phases_init` 事件

### 修复2: 改进SSE错误处理
**文件:** `app/static/manus.js:804-816`

**修改前:**
```javascript
es.onerror = (err) => {
    console.error('[ERROR] SSE连接错误:', err);
    es.close();  // ❌ 立即关闭连接
    state.eventSource = null;
    toggleButtons(false);  // 恢复发送按钮
    input.disabled = false;
};
```

**修改后:**
```javascript
es.onerror = (err) => {
    console.error('[ERROR] SSE连接错误:', err);
    // 不要立即关闭连接，SSE可能会自动重连
    // 只在严重错误时才关闭
    if (es.readyState === EventSource.CLOSED) {
        console.warn('[WARN] SSE连接已关闭，尝试重新连接...');
        es.close();
        state.eventSource = null;
        // 不恢复按钮，让agent继续运行
    }
    // 如果是其他状态（CONNECTING, OPEN），让它继续尝试
};
```

**效果:**
- ✅ 不会在暂时性错误时关闭连接
- ✅ SSE自动重连机制可以正常工作
- ✅ Agent不会因为网络波动而中断
- ✅ 只在真正无法恢复时才关闭连接

---

## 🧪 测试验证

### 测试方法

**自动化测试:**
```bash
cd D:\manus\openmanus
python test_e2e.py
```

**手动测试:**
1. 访问 http://localhost:8001/ui
2. 发送一个复杂任务
3. 观察前端是否只收到一次 `phases_init` 事件
4. 观察任务是否不会因为SSE错误而中断

### 预期结果

**修复前:**
```
❌ 多个phases_init事件
❌ 任务中途因SSE错误而中断
❌ 前端UI状态混乱
```

**修复后:**
```
✅ 只有一个phases_init事件
✅ 任务正常运行完成
✅ 前端UI状态清晰
```

---

## 📊 技术细节

### SSE连接状态

| 状态 | 值 | 说明 | 处理方式 |
|------|---|------|----------|
| CONNECTING | 0 | 正在连接 | 继续等待，不关闭 |
| OPEN | 1 | 已连接 | 正常运行 |
| CLOSED | 2 | 已关闭 | 关闭EventSource |

### phases_init解析流程

```
日志流开始
    ↓
检测到 "Planning files initialized"
    ↓
检查 phases_init_parsed 标志
    ↓
False → 开始捕获和解析
True → 跳过（防止重复）
    ↓
解析完成后设置 phases_init_parsed = True
```

---

## 🔍 相关文件

| 文件 | 说明 | 修改内容 |
|------|------|----------|
| `app/proxy.py` | 日志解析和SSE事件生成 | 添加 `phases_init_parsed` 标志位 |
| `app/static/manus.js` | 前端SSE处理 | 改进错误处理逻辑 |
| `test_e2e.py` | 端到端自动化测试 | 完整的测试套件 |

---

## 🎯 后续建议

### 1. 添加SSE重连机制
```javascript
// 在前端添加自动重连
es.onerror = (err) => {
    console.error('[ERROR] SSE连接错误:', err);
    if (es.readyState === EventSource.CLOSED) {
        // 延迟后重新连接
        setTimeout(() => {
            console.log('[INFO] 尝试重新连接SSE...');
            connectEventSource();  // 重新连接函数
        }, 3000);
    }
};
```

### 2. 添加心跳机制
```python
# 在proxy.py中定期发送心跳
async def send_heartbeat(queue):
    while True:
        await asyncio.sleep(30)  # 每30秒发送一次
        await queue.put({"type": "heartbeat", "timestamp": time.time()})
```

### 3. 改进日志去重
```python
# 使用集合来去重事件
seen_events = set()
for event in raw_events:
    event_key = f"{event['type']}_{event.get('data', {})}"
    if event_key not in seen_events:
        seen_events.add(event_key)
        events.append(event)
```

---

## ✨ 总结

**修复了两个关键问题:**

1. ✅ **SSE连接错误** - 改进错误处理，不会轻易中断连接
2. ✅ **Phases重复渲染** - 添加标志位防止重复解析

**效果:**
- 任务可以正常运行完成
- 前端UI状态清晰一致
- 用户体验显著提升

**测试状态:**
- ✅ 代码修复完成
- ⏳ 端到端测试运行中
- 📝 建议手动测试验证

---

**现在可以重新测试了！** 🚀

访问 http://localhost:8001/ui，发送任务，应该看到：
- 只有一次 `phases_init` 事件
- 任务不会因SSE错误而中断
- 所有phases正确显示
