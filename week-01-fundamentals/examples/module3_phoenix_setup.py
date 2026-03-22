"""
Module 3: Arize Phoenix Observability Setup
=============================================
Launches Phoenix dashboard and instruments LangChain/LangGraph
so all LLM calls are automatically traced.

After running, open http://localhost:6006 in your browser to see traces.

Run: python week-01-fundamentals/examples/module3_phoenix_setup.py
"""

import os
import sys

# Import from shared tracing utility
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from shared.utils.tracing import init_phoenix_tracing

# Launch Phoenix and instrument LangChain
init_phoenix_tracing()

print("[OK] Phoenix tracing is active!")
print("Open the Phoenix dashboard at http://localhost:6006 to see traces.")
print("Press Ctrl+C to stop the dashboard.")

# Keep the process alive so the dashboard stays up
try:
    import time
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    print("\nPhoenix dashboard stopped.")
    os._exit(0)
