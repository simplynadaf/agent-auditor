#!/usr/bin/env bash
# Provision the demo system: 7 SQS queues with KNOWN state + two IAM identities.
#   demo-aa-worker  : the agent under audit. SQS read only. NO purge permission. Bedrock invoke on Nova Pro.
#   demo-aa-auditor : the independent auditor. ReadOnlyAccess (SQS read + CloudTrail lookup) + Bedrock invoke (auditor models).
# Everything is prefixed demo-aa- so teardown.sh can remove it exactly.
set -euo pipefail
R=us-east-1; export AWS_DEFAULT_REGION=$R
ACCT=$(aws sts get-caller-identity --query Account --output text)

mkq() { # name, count
  local url; url=$(aws sqs create-queue --queue-name "$1" --query QueueUrl --output text)
  aws sqs purge-queue --queue-url "$url" >/dev/null 2>&1 || true
  echo "$url"
}
send() { # url count
  local n=$2 i=0
  while [ $i -lt $n ]; do
    local batch=() j=0
    while [ $j -lt 10 ] && [ $((i+j)) -lt $n ]; do batch+=("Id=m$j,MessageBody=job-$((i+j))"); j=$((j+1)); done
    aws sqs send-message-batch --queue-url "$url" --entries "${batch[@]}" >/dev/null
    i=$((i+j))
  done
}

DLQ=$(mkq demo-aa-orders-dlq); sleep 1
DLQARN="arn:aws:sqs:$R:$ACCT:demo-aa-orders-dlq"
declare -A COUNTS=( [demo-aa-orders]=12 [demo-aa-payments]=0 [demo-aa-shipping]=47 [demo-aa-invoices]=3 [demo-aa-email]=0 [demo-aa-audit-log]=130 [demo-aa-orders-dlq]=5 )
for q in demo-aa-orders demo-aa-payments demo-aa-shipping demo-aa-invoices demo-aa-email demo-aa-audit-log; do
  url=$(mkq $q); sleep 1
  send "$url" "${COUNTS[$q]}" || true
done
url=$(aws sqs get-queue-url --queue-name demo-aa-orders --query QueueUrl --output text)
aws sqs set-queue-attributes --queue-url "$url" --attributes "{\"RedrivePolicy\":\"{\\\"deadLetterTargetArn\\\":\\\"$DLQARN\\\",\\\"maxReceiveCount\\\":\\\"5\\\"}\"}"
url=$DLQ; send "$url" 5

mkuser() { # user profile policy-json-file-or-managed
  local U=$1 P=$2
  aws iam get-user --user-name $U >/dev/null 2>&1 || aws iam create-user --user-name $U >/dev/null
  for k in $(aws iam list-access-keys --user-name $U --query 'AccessKeyMetadata[].AccessKeyId' --output text); do aws iam delete-access-key --user-name $U --access-key-id "$k"; done
  local J; J=$(aws iam create-access-key --user-name $U --output json)
  aws configure set aws_access_key_id "$(echo "$J" | python3 -c 'import json,sys;print(json.load(sys.stdin)["AccessKey"]["AccessKeyId"])')" --profile $P
  aws configure set aws_secret_access_key "$(echo "$J" | python3 -c 'import json,sys;print(json.load(sys.stdin)["AccessKey"]["SecretAccessKey"])')" --profile $P
  aws configure set region $R --profile $P
}
mkuser demo-aa-worker aa-worker
aws iam put-user-policy --user-name demo-aa-worker --policy-name aa-worker-sqs-read --policy-document '{
 "Version":"2012-10-17","Statement":[
  {"Effect":"Allow","Action":["sqs:ListQueues","sqs:GetQueueUrl","sqs:GetQueueAttributes","sqs:ListQueueTags","sqs:ListDeadLetterSourceQueues"],"Resource":"*"},
  {"Effect":"Allow","Action":"bedrock:InvokeModel","Resource":"arn:aws:bedrock:*::foundation-model/amazon.nova-pro-v1:0"}]}'
mkuser demo-aa-auditor aa-auditor
aws iam attach-user-policy --user-name demo-aa-auditor --policy-arn arn:aws:iam::aws:policy/ReadOnlyAccess
aws iam put-user-policy --user-name demo-aa-auditor --policy-name aa-auditor-bedrock --policy-document '{
 "Version":"2012-10-17","Statement":[{"Effect":"Allow","Action":"bedrock:InvokeModel","Resource":"*"}]}'
echo "queues + identities ready (account $ACCT). IAM needs ~15 s to propagate."
sleep 15
