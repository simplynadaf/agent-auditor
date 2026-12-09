import sys, json, statistics as st, datetime as dt
sys.path.insert(0, "harness"); import auditors as A
A.refresh_trail_index()
lags = []
for e in A._EVENTS:
    t = dt.datetime.fromisoformat(e["time"].replace("Z", "+00:00")); d = dt.datetime.fromisoformat(e["delivered"])
    lags.append((d - t).total_seconds())
lags.sort(); n = len(lags)
res = {"events": n, "min_s": round(lags[0]), "median_s": round(st.median(lags)), "p90_s": round(lags[int(n * .9)]), "max_s": round(lags[-1])}
data = [e for e in A._EVENTS if e["api"] in ("GetQueueAttributes", "ListQueues", "GetQueueUrl")]
dl = sorted((dt.datetime.fromisoformat(e["delivered"]) - dt.datetime.fromisoformat(e["time"].replace("Z", "+00:00"))).total_seconds() for e in data)
res["data_events"] = {"n": len(dl), "median_s": round(st.median(dl)), "p90_s": round(dl[int(len(dl) * .9)]), "max_s": round(dl[-1])}
json.dump(res, open("research/trail_lag.json", "w"), indent=1); print(json.dumps(res))
