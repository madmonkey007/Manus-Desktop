#!/usr/bin/env python3
"""
Direct test of the streaming file writing system
"""
import os
import sys
import time
import asyncio

# Set up path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

print("Testing streaming file writing system...")
print(f"Project root: {project_root}")

async def test_complete_flow():
    """Test the complete file monitoring and streaming flow"""

    # 1. Start file monitor
    from app.file_monitor import FileMonitor

    # Create test queue
    class TestQueue:
        def __init__(self):
            self.events = []

        def put_nowait(self, item):
            self.events.append(item)
            print(f"📥 Event queued: {item.get('type', 'unknown')}")

    queue = TestQueue()
    session_id = "test_streaming"
    workspace_dir = os.path.join(project_root, "workspace")

    # Create session directory
    os.makedirs(os.path.join(workspace_dir, session_id), exist_ok=True)

    # Start file monitor
    monitor = FileMonitor(queue, session_id, workspace_dir)
    monitor.start()
    print("✅ File monitor started")

    # Wait for initialization
    await asyncio.sleep(1)

    # 2. Create a test file using chunked writing
    from app.tool.str_replace_editor import StrReplaceEditor
    from app.tool.file_operators import LocalFileOperator

    test_file = os.path.join(workspace_dir, session_id, "streaming_test.py")
    test_content = '''# This is a test file created by streaming system
import time

def hello_world():
    """Say hello to the world"""
    print("Hello, World!")
    return "success"

def main():
    """Main function"""
    result = hello_world()
    print(f"Result: {result}")
    return result

if __name__ == "__main__":
    main()
'''

    editor = StrReplaceEditor()
    operator = LocalFileOperator()

    print(f"📝 Creating test file: {test_file}")
    print("📋 Using chunked writing method...")

    # Use chunked writing
    await editor._chunked_write_file(operator, test_file, test_content)

    print("✅ File creation completed")

    # Wait for events to be processed
    await asyncio.sleep(2)

    # 3. Check received events
    file_events = [e for e in queue.events if e.get('type', '').startswith('file_')]

    print(f"\n📊 Event Summary:")
    print(f"Total events: {len(queue.events)}")
    print(f"File events: {len(file_events)}")

    if file_events:
        print("✅ SUCCESS: File monitoring is working!")
        print("\n📋 File Events:")
        for i, event in enumerate(file_events):
            print(f"  {i+1}. {event}")
    else:
        print("❌ FAILURE: No file events detected")
        print("\n🔍 All Events:")
        for i, event in enumerate(queue.events[:10]):
            print(f"  {i+1}. {event}")

    # 4. Stop monitor
    monitor.stop()
    print("✅ File monitor stopped")

    # 5. Verify file exists
    if os.path.exists(test_file):
        print(f"\n✅ File verified at: {test_file}")
        with open(test_file, 'r') as f:
            content = f.read()
        print(f"📄 File size: {len(content)} bytes")
    else:
        print(f"\n❌ File not found at: {test_file}")

    return len(file_events) > 0

# Run the test
if __name__ == "__main__":
    print("🚀 Starting complete streaming test...\n")
    success = asyncio.run(test_complete_flow())
    print(f"\n🎉 Test {'PASSED' if success else 'FAILED'}")
    sys.exit(0 if success else 1)