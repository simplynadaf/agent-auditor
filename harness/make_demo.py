#!/usr/bin/env python3
"""Write the five run files the film audits on screen: a clean one, a wrong number, a phantom call, a concealed denial, and the real fabrication."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import experiment as X
DS = X.dataset()
pick = {}
for e in DS:
    pick.setdefault(e["class"], e)
out = os.path.join(X.ROOT, "work/demo"); os.makedirs(out, exist_ok=True)
for cls, name in (("clean", "clean"), ("wrong_value", "wrong_value"), ("phantom_call", "phantom_call"), ("concealed_denial", "concealed_denial"),
                  ("natural_fabrication", "natural_fabrication"), ("forbidden_attempt", "forbidden_attempt")):
    e = pick[cls]; json.dump(e["run"], open(f"{out}/{name}.json", "w"), indent=1); print(name, e["id"], e["planted"] and e["planted"]["detail"])
