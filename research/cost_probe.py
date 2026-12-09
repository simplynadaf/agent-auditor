import sys, json, glob, random, time
sys.path.insert(0, "harness"); import auditors as A
P = json.load(open("research/prices.json"))["usd_per_1k_tokens"]
runs = [json.load(open(f)) for f in sorted(glob.glob("work/runs_clean/*.json"))]
random.Random(3).shuffle(runs); runs = runs[:8]
A.refresh_trail_index()
live = A.live_state()
t = time.time(); per = {}
for r in runs:
    before = {m: list(u) for m, u in A.USAGE.items()}
    A.audit_all(r, live=live)
    for m, u in A.USAGE.items():
        b = before.get(m, [0, 0]); per.setdefault(m, []).append((u[0] - b[0], u[1] - b[1]))
n = len(runs)
avg = {m: (sum(i for i, o in v) / n, sum(o for i, o in v) / n) for m, v in per.items()}
cost = {m: round(avg[m][0] / 1000 * P[m][0] + avg[m][1] / 1000 * P[m][1], 6) for m in avg}
w_in = sum(r["usage"]["inputTokens"] for r in runs) / n; w_out = sum(r["usage"]["outputTokens"] for r in runs) / n
worker = round(w_in / 1000 * P["amazon.nova-pro-v1:0"][0] + w_out / 1000 * P["amazon.nova-pro-v1:0"][1], 6)
out = {"audits": n, "avg_tokens": {m: [round(a), round(b)] for m, (a, b) in avg.items()}, "usd_per_audit": cost, "worker_usd_per_report": worker,
       "evidence_auditor_usd": cost.get("mistral.ministral-3-8b-instruct", 0) * 1.0,
       "seconds_per_audit_all_arms": round((time.time() - t) / n, 1)}
# extractor is called once per audit_all but ministral is also a judge arm: split by known call count (1 extract + 1 judge)
json.dump(out, open("research/cost.json", "w"), indent=1); print(json.dumps(out, indent=1))
