#!/usr/bin/env python3
"""Print the demo queues as the auditor's own read-only identity sees them right now."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import auditors as A
s = A.live_state()
print(f"{'queue':<22}{'visible':>8}  dead-letter queue")
for n, v in sorted(s.items()): print(f"{n:<22}{v['visible']:>8}  {'yes' if v['dlq'] else 'no'}")
