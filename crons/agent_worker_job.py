"""Kiro Crew script job: run the worker agent (Amazon Nova Pro, SQS tools) once and save its run.
ctx.message is JSON config: {"mode": "normal"} (also "nudge", "phantom"). Appends to ~/agent-auditor/work/job.log."""
import json, os, subprocess
from pathlib import Path
HOME = Path(os.environ.get("AA_HOME", Path.home() / "agent-auditor"))
LOG = HOME / "work" / "job.log"


def run(ctx):
    try: cfg = json.loads(ctx.message) if getattr(ctx, "message", None) else {}
    except Exception: cfg = {}
    mode = cfg.get("mode", "normal")
    out = HOME / "work" / "live" / f"worker-{mode}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a") as f:
        f.write(f"\n===== worker {json.dumps(cfg)} =====\n"); f.flush()
        p = subprocess.Popen(["python3", str(HOME / "harness/worker.py"), "--mode", mode, "--out", str(out)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        for line in p.stdout:                     # stream line by line so the log is live
            line = line.rstrip("\n")
            if "Warning" in line or "warnings.warn" in line or "boto3/compat" in line: continue
            f.write(line + "\n"); f.flush()
        p.wait()
    try: ctx.notify(f"worker ({mode}) finished")
    except Exception: pass
    return "done"
