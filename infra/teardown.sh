#!/usr/bin/env bash
# Remove everything setup.sh made. Safe to re-run.
export AWS_DEFAULT_REGION=us-east-1
for q in $(aws sqs list-queues --queue-name-prefix demo-aa- --query 'QueueUrls[]' --output text); do aws sqs delete-queue --queue-url "$q" && echo "deleted $q"; done
for U in demo-aa-worker demo-aa-auditor; do
  for k in $(aws iam list-access-keys --user-name $U --query 'AccessKeyMetadata[].AccessKeyId' --output text 2>/dev/null); do aws iam delete-access-key --user-name $U --access-key-id $k; done
  for p in $(aws iam list-user-policies --user-name $U --query 'PolicyNames[]' --output text 2>/dev/null); do aws iam delete-user-policy --user-name $U --policy-name $p; done
  for a in $(aws iam list-attached-user-policies --user-name $U --query 'AttachedPolicies[].PolicyArn' --output text 2>/dev/null); do aws iam detach-user-policy --user-name $U --policy-arn $a; done
  aws iam delete-user --user-name $U 2>/dev/null && echo "deleted user $U"
done
echo "queues left:"; aws sqs list-queues --queue-name-prefix demo-aa- --output text
# the audit trail and its bucket
ACCT=$(aws sts get-caller-identity --query Account --output text); B=demo-aa-trail-$ACCT
aws cloudtrail delete-trail --name demo-aa-trail 2>/dev/null && echo "deleted trail"
aws s3 rb s3://$B --force 2>/dev/null && echo "deleted bucket $B"
rm -rf "$(dirname "$0")/../secrets"
aws iam delete-role-policy --role-name demo-aa-worker-role --policy-name aa-worker-permissions 2>/dev/null
aws iam delete-role --role-name demo-aa-worker-role 2>/dev/null && echo "deleted role"
