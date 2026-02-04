# 🎨 前端开发指南

## 📂 前端文件结构

```
app/static/
├── manus.html          # 主界面 HTML
├── manus.js            # 主界面 JavaScript
├── manus.css           # 样式文件
├── login.html          # 登录页面
├── simple.html         # 简化版界面
├── test.html           # 测试页面
├── manus_debug.js      # 调试脚本
├── styles.css          # 通用样式
└── favicon.ico         # 网站图标
```

## 🚀 快速开始

### 1. 切换到前端分支
```powershell
.zcf\goto-worktree.bat frontend
```

### 2. 验证当前分支
```powershell
git branch --show-current
# 应该显示: frontend
```

### 3. 查看前端文件
```powershell
# 查看 HTML 文件
cat app/static/manus.html

# 查看 JavaScript 文件
cat app/static/manus.js

# 查看 CSS 文件
cat app/static/manus.css
```

## 🎯 前端开发任务

### 任务 1: 修改主界面
```powershell
# 编辑主界面 HTML
code app/static/manus.html

# 编辑主界面 JavaScript
code app/static/manus.js

# 编辑样式
code app/static/manus.css
```

### 任务 2: 优化样式
```powershell
# 修改主样式文件
code app/static/manus.css

# 修改通用样式
code app/static/styles.css
```

### 任务 3: 添加新功能
```powershell
# 在 manus.js 中添加新功能
code app/static/manus.js

# 在 manus.html 中添加新元素
code app/static/manus.html
```

## 📝 开发工作流

### 1. 修改前端文件
```powershell
# 编辑文件
code app/static/manus.js

# 查看更改
git diff app/static/manus.js
```

### 2. 测试前端
```powershell
# 在浏览器中打开
start app/static/manus.html

# 或使用简单版本
start app/static/simple.html
```

### 3. 提交更改
```powershell
# 查看状态
git status

# 添加更改的文件
git add app/static/manus.js
git add app/static/manus.css

# 提交
git commit -m "Frontend: Update UI style"
```

### 4. 同步到主分支
```powershell
# 切换到 master 分支
.zcf\goto-worktree.bat master

# 合并前端更改
git merge frontend

# 推送到远程（如果需要）
git push origin master
```

## 🎨 前端技术栈

### HTML
- **manus.html**: 主界面，包含完整的 UI 组件
- **login.html**: 登录页面
- **simple.html**: 简化版界面，用于快速测试
- **test.html**: 测试页面

### JavaScript
- **manus.js**: 主逻辑，包含：
  - 消息处理
  - 界面更新
  - 事件监听
  - API 调用

### CSS
- **manus.css**: 主样式文件
- **styles.css**: 通用样式

## 💡 常见操作

### 查看文件更改
```powershell
# 查看未提交的更改
git diff

# 查看特定文件的更改
git diff app/static/manus.js

# 查看已暂存的更改
git diff --staged
```

### 撤销更改
```powershell
# 撤销工作区的更改
git restore app/static/manus.js

# 撤销暂存的更改
git restore --staged app/static/manus.js
```

### 查看提交历史
```powershell
# 查看最近的提交
git log --oneline -5

# 查看特定文件的提交历史
git log --oneline app/static/manus.js
```

## 🔧 调试技巧

### 1. 使用浏览器开发者工具
```powershell
# 在浏览器中打开文件
start app/static/manus.html

# 按 F12 打开开发者工具
# - Console: 查看 JavaScript 错误
# - Network: 查看 API 请求
# - Elements: 检查 HTML 元素
```

### 2. 使用调试脚本
```javascript
// 在 manus.js 中添加调试日志
console.log('Debug: Variable value', variable);

// 或使用专门的调试文件
// app/static/manus_debug.js
```

### 3. 测试不同页面
```powershell
# 测试主界面
start app/static/manus.html

# 测试简化版
start app/static/simple.html

# 测试登录页
start app/static/login.html
```

## 📦 与后端集成

### 前后端分离开发
```powershell
# Terminal 1: 前端开发
.zcf\goto-worktree.bat frontend
# 修改前端文件

# Terminal 2: 后端开发
.zcf\goto-worktree.bat backend
# 修改后端代码（后端分支待创建）

# Terminal 3: 主分支
.zcf\goto-worktree.bat master
# 合并前端和后端更改
```

### API 集成
前端通过以下方式与后端通信：
- **SSE (Server-Sent Events)**: 实时消息流
- **Fetch API**: 标准 HTTP 请求
- **WebSocket**: 双向通信（如果使用）

## 🎯 示例任务

### 示例 1: 修改按钮样式
```powershell
# 1. 切换到前端分支
.zcf\goto-worktree.bat frontend

# 2. 编辑 CSS 文件
code app/static/manus.css

# 添加自定义样式
.btn-custom {
    background-color: #007bff;
    color: white;
    padding: 10px 20px;
    border: none;
    border-radius: 5px;
}

# 3. 在 HTML 中使用
code app/static/manus.html
# 添加: <button class="btn-custom">点击我</button>

# 4. 测试
start app/static/manus.html

# 5. 提交
git add app/static/manus.css app/static/manus.html
git commit -m "Frontend: Add custom button style"
```

### 示例 2: 添加新的 JavaScript 功能
```powershell
# 1. 切换到前端分支
.zcf\goto-worktree.bat frontend

# 2. 编辑 JavaScript
code app/static/manus.js

# 添加新功能
function newFeature() {
    console.log('New feature activated');
    // 你的代码
}

// 绑定到按钮
document.getElementById('myButton').addEventListener('click', newFeature);

# 3. 在 HTML 中添加按钮
code app/static/manus.html
# 添加: <button id="myButton">执行新功能</button>

# 4. 测试
start app/static/manus.html

# 5. 提交
git add app/static/manus.js app/static/manus.html
git commit -m "Frontend: Add new feature function"
```

## 🔄 与其他分支同步

### 从主分支获取最新更改
```powershell
# 在前端分支中
.zcf\goto-worktree.bat frontend

# 拉取主分支的更改
git merge master
```

### 将前端更改合并到主分支
```powershell
# 在前端分支完成开发后
.zcf\goto-worktree.bat frontend
git commit -am "Frontend: Complete UI updates"

# 切换到主分支
.zcf\goto-worktree.bat master

# 合并前端更改
git merge frontend
```

## 📚 参考资源

- **前端文件位置**: `app/static/`
- **主界面**: `app/static/manus.html`
- **主脚本**: `app/static/manus.js`
- **主样式**: `app/static/manus.css`
- **调试脚本**: `app/static/manus_debug.js`

## ✅ 检查清单

在提交前端更改前，确保：
- [ ] 在浏览器中测试了所有更改
- [ ] 检查了控制台是否有错误
- [ ] 测试了不同页面（HTML 文件）
- [ ] 验证了样式在不同浏览器中的显示
- [ ] 添加了有意义的提交信息
- [ ] 更新了相关文档（如果需要）

## 🚀 立即开始

```powershell
# 切换到前端分支
.zcf\goto-worktree.bat frontend

# 开始编辑
code app/static/manus.html
code app/static/manus.js
code app/static/manus.css

# 测试
start app/static/manus.html

# 提交
git add app/static/
git commit -m "Frontend: Your changes here"
```

祝你前端开发愉快！🎨
