#!/usr/bin/env python3
"""
Test SSE events by directly calling the endpoint
"""
import requests
import json
import time

def test_sse_events():
    """Test SSE events by making a direct request"""
    print("Testing SSE events...")

    # Test the SSE endpoint
    try:
        # Make a GET request to the SSE endpoint
        response = requests.get(
            'http://localhost:8001/manus/run_sse',
            params={
                'prompt': 'Create a Python file named test.py with the following content:\nprint("Hello World!")\ndef test(): return "success"',
                'sid': 'test_session'
            },
            stream=True,
            timeout=30
        )

        print(f"Response status: {response.status_code}")
        print(f"Content-Type: {response.headers.get('Content-Type')}")

        if response.status_code == 200:
            print("SSE connection established, reading events...")

            event_count = 0
            for line in response.iter_lines():
                if line:
                    line_str = line.decode('utf-8')

                    if line_str.startswith('data: '):
                        try:
                            data = json.loads(line_str[6:])  # Remove 'data: ' prefix
                            event_count += 1
                            print(f"Event {event_count}: {data.get('type', 'unknown')}")
                            if data.get('type') in ['file_operation_start', 'file_content_chunk', 'file_operation_complete']:
                                print(f"FILE EVENT DETECTED: {data}")
                                print("SUCCESS: File monitoring is working!")
                            elif data.get('type') == 'log':
                                # Show log messages too (safe encoding)
                                try:
                                    log_text = str(data.get('text', ''))[:100]
                                    # Remove any non-ASCII characters
                                    safe_text = ''.join(c for c in log_text if ord(c) < 128)
                                    print(f"Log: {safe_text}...")
                                except:
                                    print("Log: [content skipped]")

                            if data.get('type') == 'status' and data.get('value') == 'done':
                                print("Task completed!")
                                # Wait a bit more to ensure all file events are processed
                                import time
                                time.sleep(2)
                                break
                        except json.JSONDecodeError as e:
                            print(f"JSON parse error: {e}")

                if event_count > 100:  # Safety limit
                    break

        else:
            print(f"Request failed: {response.status_code}")
            print(response.text[:500])

    except requests.exceptions.RequestException as e:
        print(f"Request error: {e}")

if __name__ == "__main__":
    test_sse_events()