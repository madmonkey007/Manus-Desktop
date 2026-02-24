#!/usr/bin/env python3
"""
Simple server startup script for testing
"""
import sys
import os

os.chdir(r"D:\manus\openmanus")
sys.path.insert(0, r"D:\manus\openmanus")

print("=" * 60)
print("OpenManus Server Startup")
print("=" * 60)

try:
    print("[1/2] Importing modules...")
    import uvicorn
    print("  - uvicorn: OK")

    from app.proxy import app
    print("  - app.proxy: OK")

    print("\n[2/2] Starting server on http://localhost:8001")
    print("Press Ctrl+C to stop the server")
    print("=" * 60)

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8001,
        log_level="info",
        access_log=True
    )

except KeyboardInterrupt:
    print("\n[STOPPED] Server stopped by user")
except Exception as e:
    print(f"\n[ERROR] {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
