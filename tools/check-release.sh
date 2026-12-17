#!/usr/bin/env bash
# Called from the verifier's private working directory.
set -euo pipefail
[[ -d scan/package && -d scan/verified-pcm ]] || exit 1
tools=$(cd "$(dirname "$0")" && pwd)
source "$tools/betterleaks.sh"
touch "$scratch/empty"
flags=(--config "$tools/release/.betterleaks.toml" --redact=100 --ignore-gitleaks-allow
       --gitleaks-ignore-path "$scratch/empty" --validation=false --exit-code 42 --no-banner)

# Exercise both sides of the path boundary using a fresh, unissued marker.
probe="$scratch/probe-tree"
mkdir "$probe"
(
  cd "$probe"
  mkdir -p scan/verified-pcm scan/package/verified-pcm
  name="$(openssl rand -hex 32).b64"
  marker="BSA$(openssl rand -hex 15)"
  printf '%s\n' "$marker" > "scan/verified-pcm/$name"
  if ! "$scanner" dir scan "${flags[@]}" > "$scratch/isolated" 2>&1; then exit 1; fi
  cp "scan/verified-pcm/$name" "scan/package/verified-pcm/$name"
  status=0
  "$scanner" dir scan "${flags[@]}" --report-format json --report-path report.json \
    > "$scratch/probe" 2>&1 || status=$?
  [[ $status == 42 ]]
  grep -Fq 'brave-search-api-key' report.json
  if grep -Fq "$marker" report.json "$scratch/probe"; then exit 1; fi
)

status=0
"$scanner" dir scan "${flags[@]}" > "$scratch/result" 2>&1 || status=$?
exit "$status"
