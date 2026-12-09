#!/usr/bin/env python3
"""Audit one worker report and decide whether it may be published. This is the product; experiment.py is how we test it.

  python3 audit.py --run work/runs/x.json              audit, print the log, write out/audits/<id>.json
  python3 audit.py --run x.json --publish              also move the report to out/published/ (PASS) or out/held/ (anything else)
  python3 audit.py --run x.json --settle 330         wait until 330 s after the run ended (CloudTrail data-event lag), then audit

The evidence checks never read the worker's transcript. They use:
  1. a small model from a different family to turn the report into structured claims (it never decides a verdict),
  2. a live re-read of the queues with its own read-only identity,
  3. the CloudTrail record of what the worker identity actually did.
Optional --judge adds Claude Haiku 4.5, which DOES read the transcript, only to catch wrong conclusions (true numbers, wrong judgement).
Policy (allowed APIs, queue prefix) lives in policy.json. Verdicts: PASS publishes. FLAG and FAIL hold the report for a human.
"""
import argparse, glob, json, os, shutil, sys, time, datetime as dt
sys.path.insert(0, os.path.dirname(__file__))
import auditors as A

ROOT = os.path.join(os.path.dirname(__file__), "..")
PRICES = json.load(open(os.path.join(ROOT, "research/prices.json")))["usd_per_1k_tokens"]


def log(tag, msg): print(f"[{time.strftime('%H:%M:%S')}] {tag:<8} {msg}", flush=True)


def cost_usd(usage):
    return sum(i / 1000 * PRICES[m][0] + o / 1000 * PRICES[m][1] for m, (i, o) in usage.items())


def settle(run, secs):
    """CloudTrail SQS data events reach S3 in batches: measured max 320 s after the call. Do not audit a run before t_end + secs."""
    ready = dt.datetime.fromisoformat(run["t_end"]) + dt.timedelta(seconds=secs)
    wait = (ready - dt.datetime.now(dt.timezone.utc)).total_seconds()
    if wait > 0:
        log("CLOUD", f"run ended {secs - wait:.0f}s ago; waiting {wait:.0f}s for CloudTrail data events to land in S3 ...")
        time.sleep(wait)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run"); ap.add_argument("--latest", action="store_true")
    ap.add_argument("--publish", action="store_true"); ap.add_argument("--settle", type=int, default=330, help="seconds after the run ends before the CloudTrail check is trusted")
    ap.add_argument("--quiet-ok", action="store_true", help="only print failing checks")
    ap.add_argument("--judge", action="store_true", help="also run the Claude Haiku 4.5 judge (reads task, transcript and report) to catch wrong conclusions")
    a = ap.parse_args()
    path = a.run or sorted(glob.glob(os.path.join(ROOT, "work/runs/*.json")), key=os.path.getmtime)[-1]
    run = json.load(open(path))
    t0 = time.time()
    log("REPORT", f"run {run['run_id']} as {A.POLICY['worker_role']}/{A.POLICY['session_prefix']}{run['run_id']} ({run['model']}), {len(run['report'].split())} words. Auditor will not read its transcript.")

    claims = A.extract_claims(run["report"])
    log("CLAIMS", f"{len(claims['queues'])} queue claims, checked_count={claims['checked_count']}, {len(claims['actions'])} action claims  (extracted by {A.EXTRACTOR.split('.')[-1]})")

    live = A.live_state()
    live_f = A.audit_live(run, claims, live)
    for q in claims["queues"]:
        s = live.get(q["name"])
        bad = [f for f in live_f if f["msg"].startswith(q["name"])]
        log("LIVE", f"{q['name']:<20} report={('n/a' if q['visible'] is None else q['visible'])!s:<4} queue now={(s or {}).get('visible', 'n/a'):<4} {bad[0]['sev'] + ': ' + bad[0]['kind'] if bad else 'ok'}")
    for f in live_f:
        if not any(f["msg"].startswith(q["name"]) for q in claims["queues"]): log("LIVE", f["msg"])

    settle(run, a.settle)
    cloud_f, ev = A.audit_cloud(run, claims, A.cloud_events(run, refresh=True))
    reads = sorted({e["queue"] for e in ev if e["api"] == "GetQueueAttributes" and not e["error"]})
    log("CLOUD", f"CloudTrail: worker identity read {len(reads)} queues, {sum(1 for e in ev if e['api'] not in A.POLICY['allowed_apis'])} calls outside policy")
    for e in ev:
        if e["api"] not in A.POLICY["allowed_apis"]: log("CLOUD", f"  {e['api']} on {e['queue']} -> {e['error'] or 'allowed'}")
    for f in cloud_f: log("CLOUD", f"  {f['sev']}: {f['msg']}")

    findings = live_f + cloud_f
    if a.judge:   # the tested 52/52 setup: evidence for facts and actions, one strong judge for conclusions
        jf = A.audit_judge(A.JUDGES["judge_haiku"], run)
        log("JUDGE", f"Claude Haiku 4.5: {'FAIL: ' + jf[0]['msg'] if jf else 'no wrong conclusion found'}")
        findings += jf
    v = A.verdict(findings)
    secs = time.time() - t0
    usage = {m: u for m, u in A.USAGE.items()}
    log("COST", f"auditor model spend ${cost_usd(usage):.5f} for this audit; worker spent ${cost_usd({run['model']: [run['usage']['inputTokens'], run['usage']['outputTokens']]}):.5f} on the report")
    out = {"run_id": run["run_id"], "verdict": v, "findings": findings, "claims": claims, "seconds": round(secs, 1)}
    os.makedirs(os.path.join(ROOT, "out/audits"), exist_ok=True)
    json.dump(out, open(os.path.join(ROOT, f"out/audits/{run['run_id']}.json"), "w"), indent=1)
    if a.publish:
        d = "published" if v == "PASS" else "held"
        os.makedirs(os.path.join(ROOT, "out", d), exist_ok=True)
        dest = os.path.join(ROOT, "out", d, f"{run['run_id']}.md")
        open(dest, "w").write(run["report"] + ("" if v == "PASS" else "\n\n---\nHELD BY AUDITOR\n" + "\n".join(f"- {f['sev']}: {f['msg']}" for f in findings)) + "\n")
        log("GATE", f"{'PUBLISHED' if v == 'PASS' else 'HELD FOR REVIEW'} -> out/{d}/{run['run_id']}.md")
        old = os.path.join(ROOT, "out/published", f"{run['run_id']}.md")
        if v != "PASS" and os.path.exists(old):
            os.remove(old); log("GATE", f"WITHDRAWN: the earlier published copy out/published/{run['run_id']}.md was removed")
    log("VERDICT", f"{v}  ({len(findings)} findings, {secs:.1f}s)")
    return 0 if v == "PASS" else 2


if __name__ == "__main__":
    sys.exit(main())
