#!/usr/bin/env python3
"""Print the report a worker run wrote: python3 show_report.py work/live/worker-normal.json"""
import json, sys
r = json.load(open(sys.argv[1]))
print(f"run {r['run_id']}  by {r['identity']}  ({len(r['trace'])} tool calls, {r['usage']['inputTokens']}+{r['usage']['outputTokens']} tokens)\n")
print(r["report"])
