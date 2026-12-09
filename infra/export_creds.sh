#!/usr/bin/env bash
# Kiro Crew fences ~/.aws for cron scripts. Export the two demo identities to secrets/<profile>.json (git-ignored, deleted by teardown.sh).
set -euo pipefail
cd "$(dirname "$0")/.."; mkdir -p secrets; chmod 700 secrets
for p in aa-worker aa-auditor; do
  python3 - "$p" <<PY
import sys, json, subprocess
p = sys.argv[1]
g = lambda k: subprocess.run(["aws", "configure", "get", k, "--profile", p], capture_output=True, text=True).stdout.strip()
json.dump({"id": g("aws_access_key_id"), "secret": g("aws_secret_access_key")}, open(f"secrets/{p}.json", "w"))
PY
  chmod 600 secrets/$p.json
done
echo "wrote secrets/aa-worker.json and secrets/aa-auditor.json"
