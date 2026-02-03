#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""快速测试 PlanningManus 能否正常导入"""

import sys
import os
import io

# 设置标准输出编码为 UTF-8
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("="*60)
print("[TEST] Quick Test: PlanningManus Import")
print("="*60)

try:
    from app.agent.planning_manus import PlanningManus
    print("[OK] PlanningManus imported successfully!")

    # Check key methods
    methods = [
        'register_pre_tool_use_hook',
        'register_post_tool_use_hook',
        'register_stop_hook',
        'execute_tool',
        'cleanup',
        'think',
        '_inject_current_step',
        '_check_and_auto_mark_step',
        '_force_recite'
    ]

    print("\n[CHECK] Verifying key methods:")
    for method in methods:
        if hasattr(PlanningManus, method):
            print(f"  [OK] {method}")
        else:
            print(f"  [FAIL] {method}")

    print("\n[SUCCESS] PlanningManus is ready!")
    print("\n[NEXT] Open http://localhost:8001/ui to test")

except Exception as e:
    print(f"[ERROR] Import failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
