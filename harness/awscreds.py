"""One place that builds boto3 sessions.
Kiro Crew fences ~/.aws for cron scripts, so a job cannot read named profiles. infra/export_creds.sh writes the two demo identities to
secrets/<profile>.json (git-ignored); this module prefers that file and falls back to the normal profile."""
import os, json, boto3
ROOT = os.path.join(os.path.dirname(__file__), "..")


def session(profile, region="us-east-1"):
    f = os.path.join(ROOT, "secrets", f"{profile}.json")
    if os.path.exists(f):
        c = json.load(open(f))
        return boto3.Session(aws_access_key_id=c["id"], aws_secret_access_key=c["secret"], region_name=region)
    return boto3.Session(profile_name=profile, region_name=region)
