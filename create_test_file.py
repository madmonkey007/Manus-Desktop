#!/usr/bin/env python3
"""
Test file creation directly to trigger FileMonitor events
"""
import os
import time

# Create a test file in the workspace
workspace_dir = r"D:\Manus\openmanus\workspace\test_session"
os.makedirs(workspace_dir, exist_ok=True)

test_file = os.path.join(workspace_dir, "test_manual.py")
print(f"Creating test file: {test_file}")

with open(test_file, 'w') as f:
    f.write('print("Manual test file!")\ndef manual_test():\n    return "manual success"\n')

print("File created. Check SSE events now...")
time.sleep(5)
print("Test complete.")