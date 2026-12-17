#!/usr/bin/env bash
# Scan a proposed index or the available history without sending findings upstream.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
case "${1:-staged}" in
  staged) scope=(git --staged) ;;
  history) scope=(git --log-opts=--all) ;;
  *) echo 'Choose staged or history.' >&2; exit 2 ;;
esac

source tools/betterleaks.sh
printf '[extend]\nuseDefault = true\n' > "$scratch/default.toml"
touch "$scratch/empty"
flags=(--redact=100 --config "$scratch/default.toml" --ignore-gitleaks-allow
       --gitleaks-ignore-path "$scratch/empty" --validation=false --exit-code 42 --no-banner)
# Prove detection with a fresh dummy value. Keep the full output in the scratch folder.
sample="ghp_$(openssl rand -hex 18)"
status=0
printf 'GITHUB_TOKEN="%s"\n' "$sample" | "$scanner" stdin "${flags[@]}" --isolate-rule github-pat > "$scratch/probe" 2>&1 || status=$?
if [[ $status != 42 ]] || grep -Fq "$sample" "$scratch/probe"; then
  echo 'Check scanner detection and redaction before reviewing the source.' >&2
  exit 1
fi
echo 'Synthetic marker detected and redacted.'
status=0
"$scanner" "${scope[@]}" "${flags[@]}" > "$scratch/result" 2>&1 || status=$?
case $status in
  0) echo "Source scan passed for ${1:-staged}." ;;
  42) echo 'Review the flagged content privately with a redacted local scan before sharing.' >&2; exit 1 ;;
  *) echo 'Scanner failed. Check the checkout and pinned release.' >&2; exit "$status" ;;
esac
