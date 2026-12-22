import sys, importlib

print("python", sys.version.split()[0])

# Pick the line for YOUR project. Delete or comment out the other two.
needed = ["torch", "onnx", "onnxruntime", "PIL", "numpy", "pandas", "scipy", "matplotlib", "gymnasium", "minigrid", "stable_baselines3"]              # Project 1, vision

ok = True
for m in needed:
    try:
        importlib.import_module(m)
        print("  OK   ", m)
    except Exception as e:
        ok = False
        print("  FAIL ", m, e)

print("PASS" if ok else "FAIL, fix the lines above")
