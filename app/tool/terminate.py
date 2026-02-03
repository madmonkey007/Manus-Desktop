from app.tool.base import BaseTool


_TERMINATE_DESCRIPTION = """⚠️ **CRITICAL: MANDATORY PROJECT SUMMARY BEFORE TERMINATION**

You MUST generate a professional project summary BEFORE calling this tool. DO NOT call terminate without first providing a summary.

**REQUIRED SUMMARY FORMAT:**
```markdown
# ✅ 项目完成

## 📋 项目概述
[1-2句话描述项目完成情况]

## 🎯 核心功能
- 功能1：[描述]
- 功能2：[描述]
- 功能3：[描述]

## 📁 交付文件
- `file1.ext` - [描述]
- `file2.ext` - [描述]
- `file3.ext` - [描述]

## 💡 使用说明
[简要说明如何使用/测试项目]
```

**CRITICAL RULES:**
- Provide summary in your THOUGHT or RESPONSE, NOT as a tool call
- Summary should be about the DELIVERABLES, not your thought process
- DO NOT repeat your step-by-step thinking
- DO include all generated files
- After providing the summary, THEN call this tool with status="success"

**Example of GOOD summary:**
```
✅ 网页版计算器已完成

核心功能：
- 基本运算（加减乘除）
- 清除和退格功能
- 响应式设计

交付文件：
- index.html - 主页面
- style.css - 样式文件
- script.js - 交互逻辑
```

**Example of BAD summary:**
❌ "I created a plan, then created HTML, then added CSS, then tested..." (This is just repeating your thought process)

ONLY call this tool AFTER you have provided a proper summary."""


class Terminate(BaseTool):
    name: str = "terminate"
    description: str = _TERMINATE_DESCRIPTION
    parameters: dict = {
        "type": "object",
        "properties": {
            "status": {
                "type": "string",
                "description": "The finish status of the interaction.",
                "enum": ["success", "failure"],
            }
        },
        "required": ["status"],
    }

    async def execute(self, status: str) -> str:
        """Finish the current execution"""
        return f"The interaction has been completed with status: {status}"
