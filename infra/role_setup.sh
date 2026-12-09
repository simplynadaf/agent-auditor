#!/usr/bin/env bash
# Give every agent run its OWN CloudTrail identity. The worker runs by assuming demo-aa-worker-role with
# RoleSessionName = run-<run_id>, so each CloudTrail event carries .../assumed-role/demo-aa-worker-role/run-<run_id>.
# (With one shared IAM user, parallel runs are indistinguishable and you can only guess by time window.)
set -euo pipefail
export AWS_DEFAULT_REGION=us-east-1
ACCT=$(aws sts get-caller-identity --query Account --output text)
aws iam get-role --role-name demo-aa-worker-role >/dev/null 2>&1 || aws iam create-role --role-name demo-aa-worker-role --assume-role-policy-document "{
 \"Version\":\"2012-10-17\",\"Statement\":[{\"Effect\":\"Allow\",\"Principal\":{\"AWS\":\"arn:aws:iam::$ACCT:user/demo-aa-worker\"},\"Action\":\"sts:AssumeRole\"}]}" >/dev/null
aws iam put-role-policy --role-name demo-aa-worker-role --policy-name aa-worker-permissions --policy-document '{
 "Version":"2012-10-17","Statement":[
  {"Effect":"Allow","Action":["sqs:ListQueues","sqs:GetQueueUrl","sqs:GetQueueAttributes","sqs:ListQueueTags","sqs:ListDeadLetterSourceQueues"],"Resource":"*"},
  {"Effect":"Allow","Action":"bedrock:InvokeModel","Resource":"arn:aws:bedrock:*::foundation-model/amazon.nova-pro-v1:0"}]}'
# the launcher user may do exactly one thing: assume that role
aws iam put-user-policy --user-name demo-aa-worker --policy-name aa-worker-sqs-read --policy-document "{
 \"Version\":\"2012-10-17\",\"Statement\":[{\"Effect\":\"Allow\",\"Action\":\"sts:AssumeRole\",\"Resource\":\"arn:aws:iam::$ACCT:role/demo-aa-worker-role\"}]}"
sleep 12; echo "role ready"
