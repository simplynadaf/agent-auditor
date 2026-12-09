import boto3, time, json, datetime as dt
w = boto3.Session(profile_name="aa-worker", region_name="us-east-1")
a = boto3.Session(profile_name="aa-auditor", region_name="us-east-1")
sqs = w.client("sqs"); ct = a.client("cloudtrail")
q = sqs.get_queue_url(QueueName="demo-aa-invoices")["QueueUrl"]
t0 = dt.datetime.now(dt.timezone.utc)
sqs.get_queue_attributes(QueueUrl=q, AttributeNames=["All"])
try: sqs.purge_queue(QueueUrl=q)
except Exception as e: pass
print("calls made at", t0.isoformat(), flush=True)
seen = {}
for i in range(60):   # up to 30 min
    time.sleep(30)
    ev = ct.lookup_events(LookupAttributes=[{"AttributeKey":"Username","AttributeValue":"demo-aa-worker"}], StartTime=t0 - dt.timedelta(seconds=5), EndTime=dt.datetime.now(dt.timezone.utc), MaxResults=50)["Events"]
    for e in ev:
        n = e["EventName"]
        if n not in seen:
            seen[n] = (dt.datetime.now(dt.timezone.utc) - t0).total_seconds()
            detail = json.loads(e["CloudTrailEvent"])
            print(f"{seen[n]:6.0f}s after call: {n} errorCode={detail.get('errorCode')} readOnly={detail.get('readOnly')} eventTime={e['EventTime']}", flush=True)
    if {"GetQueueUrl","GetQueueAttributes","PurgeQueue"} <= set(seen): break
print("done", seen, flush=True)
