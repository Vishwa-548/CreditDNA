import os
import sys

BACKEND_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ML_ROOT = os.path.abspath(os.path.join(BACKEND_ROOT, "..", "ml"))
for path in (BACKEND_ROOT, ML_ROOT):
    if path not in sys.path:
        sys.path.insert(0, path)
