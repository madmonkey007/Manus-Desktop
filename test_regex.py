import re

# Test actual log line
test_line = "✨ Manus's thoughts: test content"

pattern = r"Manus's thoughts:\s*(.*)$"
match = re.search(pattern, test_line, re.DOTALL)

if match:
    print("MATCH SUCCESS")
    print("Content:", match.group(1))
else:
    print("MATCH FAILED")
    print("Test line:", test_line)
