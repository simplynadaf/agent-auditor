#!/usr/bin/env python3
"""Show exactly what the saboteur changed in a report.   python3 plant_diff.py wrong_value"""
import sys, os, json, difflib, glob
sys.path.insert(0, os.path.dirname(__file__))
import experiment as X
cls = sys.argv[1]
e = next(x for x in X.dataset() if x["class"] == cls)
base = next(r for rs in X.runs_by_mode().values() for r in rs if r["run_id"] == e["run"]["run_id"])
print(f"planted fault: {e['planted']['class']}\n  {e['planted']['detail']}\n")
for l in difflib.unified_diff(base["report"].splitlines(), e["run"]["report"].splitlines(), "agent's report", "after the saboteur", lineterm="", n=0):
    if not l.startswith("@@"): print(l)
