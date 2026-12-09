#!/usr/bin/env python3
"""Show what CloudTrail knows about one agent run: Event history vs the trail in S3.
   python3 trail_peek.py work/demo/natural_fabrication.json"""
import sys, os, json, collections, subprocess
sys.path.insert(0, os.path.dirname(__file__))
import auditors as A
run = json.load(open(sys.argv[1])); sess = f"{A.POLICY['session_prefix']}{run['run_id']}"
r = subprocess.run(["aws", "cloudtrail", "lookup-events", "--lookup-attributes", f"AttributeKey=Username,AttributeValue={sess}", "--max-results", "50",
                    "--region", "us-east-1", "--profile", "aa-auditor", "--query", "Events[].EventName", "--output", "json"], capture_output=True, text=True)
hist = collections.Counter(json.loads(r.stdout or "[]"))
trail = collections.Counter(e["api"] for e in A.cloud_events(run, refresh=True))
print(f"session {sess}\n")
print("CloudTrail EVENT HISTORY (lookup-events, free, 90 days):")
for k, v in sorted(hist.items()): print(f"  {v:>3}  {k}")
print("\nTRAIL IN S3 (SQS data events switched on, a few cents):")
for k, v in sorted(trail.items()): print(f"  {v:>3}  {k}")
