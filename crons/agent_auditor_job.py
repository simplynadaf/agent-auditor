"""Kiro Crew script job: audit a worker run and gate its report.
ctx.message is JSON config: {"run": "work/live/worker-normal.json", "publish": true, "settle": 330}. Appends to ~/agent-auditor/work/job.log."""
import json, os, subprocess
from pathlib import Path
HOME = Path(os.environ.get("AA_HOME", Path.home() / "agent-auditor"))
LOG = HOME / "work" / "job.log"


def run(ctx):
    try: cfg = json.loads(ctx.message) if getattr(ctx, "message", None) else {}
    except Exception: cfg = {}
    argv = ["python3", str(HOME / "harness/audit.py"), "--run", str(HOME / cfg.get("run", "work/live/worker-normal.json"))]
    if cfg.get("publish", True): argv.append("--publish")
    if "settle" in cfg: argv += ["--settle", str(cfg["settle"])]
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a") as f:
        f.write(f"\n===== audit {json.dumps(cfg)} =====\n"); f.flush()
        p = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        for line in p.stdout:                     # stream line by line so the log is live
            line = line.rstrip("\n")
            if "Warning" in line or "warnings.warn" in line or "boto3/compat" in line: continue
            f.write(line + "\n"); f.flush()
        p.wait()
    try: ctx.notify("audit finished")
    except Exception: pass
    return "done"
