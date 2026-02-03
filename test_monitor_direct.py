#!/usr/bin/env python3
"""
Direct test of FileMonitor functionality
"""
import os
import sys
import time
import tempfile
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_file_monitor_directly():
    """Test FileMonitor directly by creating files manually"""
    print("Testing FileMonitor directly...")

    try:
        from app.file_monitor import FileMonitor
        print("FileMonitor imported successfully")

        # Create a temporary directory for testing
        with tempfile.TemporaryDirectory() as temp_dir:
            print(f"Test directory: {temp_dir}")

            # Create a simple queue to capture events
            events_received = []

            class TestQueue:
                def put_nowait(self, event):
                    events_received.append(event)
                    print(f"EVENT RECEIVED: {event}")

            queue = TestQueue()
            session_id = "test_session"

            # Create session subdirectory
            session_dir = os.path.join(temp_dir, session_id)
            os.makedirs(session_dir, exist_ok=True)
            print(f"Created session directory: {session_dir}")

            # Start FileMonitor
            monitor = FileMonitor(queue, session_id, temp_dir)
            monitor.start()
            print("FileMonitor started")

            # Wait for monitor to initialize
            time.sleep(2)

            # Create a test file in the session directory
            test_file = os.path.join(session_dir, "test.py")
            print(f"Creating test file: {test_file}")

            with open(test_file, 'w') as f:
                f.write('print("Hello World!")\n')
                f.write('def test():\n')
                f.write('    return "success"\n')

            print("File created, waiting for events...")

            # Wait for events to be processed
            time.sleep(3)

            # Stop monitor
            monitor.stop()
            print("FileMonitor stopped")

            # Check received events
            print(f"Total events received: {len(events_received)}")
            for i, event in enumerate(events_received):
                print(f"Event {i+1}: {event}")

            # Check for file events
            file_events = [e for e in events_received if e.get('type', '').startswith('file_')]
            if file_events:
                print("SUCCESS: File events detected!")
                return True
            else:
                print("FAILURE: No file events detected")
                return False

    except Exception as e:
        print(f"Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_file_monitor_directly()
    print(f"\nTest result: {'PASS' if success else 'FAIL'}")