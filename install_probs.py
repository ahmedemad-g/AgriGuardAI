"""One-time patch: lets the report show the model's score for all 5 classes. Run inside ~/AgriGuardAI:
    .venv/bin/python install_probs.py        (backup: agriguard_before_probs.py; safe to run twice)"""
import shutil
EDITS = [
 ("decision_engine = DecisionEngine()\n", "decision_engine = DecisionEngine()\nLAST = {}  # scores of the last classified image, read by the PDF report\n"),
 ('        return "no_leaf", 0.0\n', '        LAST["scores"] = None\n        return "no_leaf", 0.0\n'),
 ("    class_id = int(np.argmax(scores))\n", '    LAST["scores"] = {c: round(float(s) * 100, 2) for c, s in zip(CLASSES, scores)}\n    class_id = int(np.argmax(scores))\n'),
]
s = open("agriguard.py").read()
if 'LAST["scores"]' in s:
    raise SystemExit("already patched")
for old, new in EDITS:
    if s.count(old) != 1:
        raise SystemExit("STOP: expected text not found in agriguard.py (nothing changed)")
    s = s.replace(old, new)
shutil.copy("agriguard.py", "agriguard_before_probs.py")
open("agriguard.py", "w").write(s)
print("patched: agriguard.py")
