#!/usr/bin/env python3
"""
Reliable OpenManus server startup
"""

import os
import sys

# Set up Python path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

print(f"Starting OpenManus from: {project_root}")
print(f"Python path: {sys.path}")

try:
    # Import and run the server
    from app.proxy import app
    import uvicorn

    print("Server imported successfully")
    print("Starting server on http://localhost:8001")

    uvicorn.run(app, host="0.0.0.0", port=8001)

except Exception as e:
    print(f"Error starting server: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)