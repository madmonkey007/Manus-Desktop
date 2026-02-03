#!/bin/bash
# Test script for streaming file writing visualization

echo "Testing streaming file writing visualization..."

# Create a test file with progressive content
cat > /tmp/test_stream.py << 'EOF'
def hello_world():
    print("Hello, World!")

if __name__ == "__main__":
    hello_world()
EOF

echo "Test file created. Now you can test the streaming visualization by:"
echo "1. Opening http://localhost:8001/ui"
echo "2. Running a command that creates a file"
echo "3. Observing the real-time file writing in the editor tab"

echo "The streaming file monitor should detect file changes and send SSE events."