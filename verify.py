"""Dependency check for Project 3 only."""

import importlib
import sys

print("python", sys.version.split()[0])
needed = ["gymnasium", "minigrid", "stable_baselines3", "numpy", "torch", "matplotlib"]
ok = True
for module in needed:
    try:
        importlib.import_module(module)
        print("  OK   ", module)
    except Exception as exc:
        ok = False
        print("  FAIL ", module, exc)

print("PASS" if ok else "FAIL: install requirements.txt in the cadfs environment")
raise SystemExit(0 if ok else 1)
