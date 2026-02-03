#!/usr/bin/env python3
"""
Simple test script for streaming file writing functionality
"""
import os
import sys
import asyncio
import tempfile
import time

# Add current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_file_monitor():
    """Test basic file monitoring functionality"""
    print("Testing file monitoring...")

    try:
        # Test imports
        from app.file_monitor import FileMonitor, FileStreamingHandler
        print("File monitor imports successful")

        # Create a temporary directory for testing
        with tempfile.TemporaryDirectory() as temp_dir:
            print(f"Test directory: {temp_dir}")

            # Create a simple queue for testing
            class MockQueue:
                def __init__(self):
                    self.messages = []

                def put_nowait(self, msg):
                    self.messages.append(msg)
                    print(f"Event: {msg.get('type', 'unknown')}")

            queue = MockQueue()

            # Create file monitor
            monitor = FileMonitor(queue, "test_session", temp_dir)
            monitor.start()

            print("Waiting for monitor to initialize...")
            time.sleep(1)

            # Test creating a file
            test_file = os.path.join(temp_dir, "test.py")
            print(f"Creating test file: {test_file}")

            with open(test_file, 'w') as f:
                f.write('print("Hello World!")\n')
                f.write('def test():\n')
                f.write('    return "success"\n')

            print("Waiting for file events...")
            time.sleep(2)

            monitor.stop()

            # Check if we received events
            event_types = [msg.get('type') for msg in queue.messages]
            print(f"Received events: {event_types}")

            if 'file_operation_start' in event_types:
                print("File creation event detected!")
                return True
            else:
                print("No file creation event detected")
                return False

    except ImportError as e:
        print(f"Import error: {e}")
        return False
    except Exception as e:
        print(f"Test error: {e}")
        return False

def test_chunked_writing():
    """Test chunked file writing"""
    print("\nTesting chunked file writing...")

    try:
        from app.tool.str_replace_editor import StrReplaceEditor
        from app.tool.file_operators import LocalFileOperator
        import tempfile

        # Create a temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            temp_file = f.name

        try:
            editor = StrReplaceEditor()
            operator = LocalFileOperator()

            # Test chunked writing
            test_content = 'print("Hello World!")\ndef test():\n    return "success"\n' * 5  # Make it larger

            # Create file using chunked writing
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

            async def create_file():
                await editor._chunked_write_file(operator, temp_file, test_content)

            loop.run_until_complete(create_file())
            loop.close()

            # Verify file was created correctly
            with open(temp_file, 'r') as f:
                content = f.read()

            if content == test_content:
                print("Chunked writing successful!")
                return True
            else:
                print("Chunked writing content mismatch")
                return False

        finally:
            os.unlink(temp_file)

    except Exception as e:
        print(f"Chunked writing test error: {e}")
        return False

if __name__ == "__main__":
    print("OpenManus Streaming File Writing Test\n")

    # Test 1: File monitoring
    monitor_ok = test_file_monitor()

    # Test 2: Chunked writing
    chunked_ok = test_chunked_writing()

    print("\nTest Results:")
    print(f"File Monitoring: {'PASS' if monitor_ok else 'FAIL'}")
    print(f"Chunked Writing: {'PASS' if chunked_ok else 'FAIL'}")

    if monitor_ok and chunked_ok:
        print("\nAll tests passed! Streaming file writing is ready.")
    else:
        print("\nSome tests failed. Check the issues above.")