#!/usr/bin/env python3

import os
import sys

# Add current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from app.proxy import app
    import uvicorn
    print("[OK] Proxy import successful")
    print("[START] Starting OpenManus server on http://localhost:8001")
    uvicorn.run(app, host="0.0.0.0", port=8001)
except ImportError as e:
    print(f"[ERROR] Import error: {e}")
    print("Please ensure all dependencies are installed with: pip install -r requirements.txt")
    sys.exit(1)