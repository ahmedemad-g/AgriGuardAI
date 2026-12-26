"""One-time patch: puts the leaf filter in front of the AI model. Run inside ~/AgriGuardAI:  python3 install_filter.py
Backs up each file as *_old.py first. Safe to run twice (it skips what is already patched)."""
import shutil

EDITS = [
 ("agriguard.py", "import onnxruntime as ort\n", "import onnxruntime as ort\nfrom leaf_filter import check_leaf\n"),
 ("agriguard.py", '        raise ValueError("Cannot read image")\n',
  '        raise ValueError("Cannot read image")\n\n    is_leaf, reason = check_leaf(image)\n    if not is_leaf:\n        print("NO LEAF:", reason)\n        return "no_leaf", 0.0\n'),
 ("modules/decision_engine.py", "        if confidence < 60:\n",
  '        if disease == "no_leaf":\n            result["alerts"].append(\n                "No wheat leaf in the image - point the camera at a leaf in good light"\n            )\n            return result\n\n        if confidence < 60:\n'),
 ("eri_engine.py", '    if disease == "healthy":\n',
  '    if disease == "no_leaf":\n        return "NORMAL"  # no plant seen: the image says nothing, the weather decides\n    if disease == "healthy":\n'),
]

for path, old, new in EDITS:
    s = open(path).read()
    if new in s:
        print("already patched:", path)
        continue
    if s.count(old) != 1:
        raise SystemExit(f"STOP: cannot patch {path} (expected text not found). Nothing else changed for this file.")
    backup = path.replace(".py", "_old.py")
    try:
        open(backup).close()
    except OSError:
        shutil.copy(path, backup)
    open(path, "w").write(s.replace(old, new))
    print("patched:", path)
print("done")
