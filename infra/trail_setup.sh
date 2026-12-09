#!/usr/bin/env bash
# CloudTrail does NOT put SQS reads (GetQueueAttributes, ListQueues, GetQueueUrl) in Event history: they are DATA events.
# To audit what an agent read, a trail with SQS data-event selectors must be running BEFORE the agent runs.
set -euo pipefail
export AWS_DEFAULT_REGION=us-east-1
ACCT=$(aws sts get-caller-identity --query Account --output text); B=demo-aa-trail-$ACCT; T=demo-aa-trail
aws s3api head-bucket --bucket $B 2>/dev/null || aws s3api create-bucket --bucket $B >/dev/null
aws s3api put-public-access-block --bucket $B --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
aws s3api put-bucket-policy --bucket $B --policy "{
 \"Version\":\"2012-10-17\",\"Statement\":[
  {\"Sid\":\"AclCheck\",\"Effect\":\"Allow\",\"Principal\":{\"Service\":\"cloudtrail.amazonaws.com\"},\"Action\":\"s3:GetBucketAcl\",\"Resource\":\"arn:aws:s3:::$B\",\"Condition\":{\"StringEquals\":{\"aws:SourceArn\":\"arn:aws:cloudtrail:us-east-1:$ACCT:trail/$T\"}}},
  {\"Sid\":\"Write\",\"Effect\":\"Allow\",\"Principal\":{\"Service\":\"cloudtrail.amazonaws.com\"},\"Action\":\"s3:PutObject\",\"Resource\":\"arn:aws:s3:::$B/AWSLogs/$ACCT/*\",\"Condition\":{\"StringEquals\":{\"s3:x-amz-acl\":\"bucket-owner-full-control\",\"aws:SourceArn\":\"arn:aws:cloudtrail:us-east-1:$ACCT:trail/$T\"}}}]}"
aws cloudtrail create-trail --name $T --s3-bucket-name $B >/dev/null 2>&1 || true
aws cloudtrail put-event-selectors --trail-name $T --advanced-event-selectors '[
 {"Name":"management","FieldSelectors":[{"Field":"eventCategory","Equals":["Management"]}]},
 {"Name":"sqs-data","FieldSelectors":[{"Field":"eventCategory","Equals":["Data"]},{"Field":"resources.type","Equals":["AWS::SQS::Queue"]}]}]' >/dev/null
aws cloudtrail start-logging --name $T
aws cloudtrail get-trail-status --name $T --query '{logging:IsLogging}' --output text
echo "trail $T -> s3://$B"
