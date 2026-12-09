#!/usr/bin/env python3
"""Something real happens AFTER the agent finished: a consumer stops and messages pile up on demo-aa-payments.
   python3 drift.py up      add 30 messages          python3 drift.py down    purge them again (restore the known state)"""
import sys, boto3
sqs = boto3.client("sqs", region_name="us-east-1")
url = sqs.get_queue_url(QueueName="demo-aa-payments")["QueueUrl"]
if sys.argv[1] == "up":
    for i in range(3): sqs.send_message_batch(QueueUrl=url, Entries=[{"Id": f"d{j}", "MessageBody": f"late-{i}-{j}"} for j in range(10)])
    print("demo-aa-payments: 30 messages added")
else:
    sqs.purge_queue(QueueUrl=url); print("demo-aa-payments: purged, back to the known state")
