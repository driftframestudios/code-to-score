#!/usr/bin/env bash
# Scan a proposed index or the available history without sending findings upstream.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
case "${1:-staged}" in
  staged) scope=(git --staged) ;;
  history) scope=(git --log-opts=--all) ;;
  *) echo 'Choose staged or history.' >&2; exit 2 ;;
esac

version=1.8.1
case "$(uname -s)-$(uname -m)" in
  Darwin-arm64) platform=darwin_arm64; digest=8e80f33b5f2a7426b390347b9fd466033723cb94b6bdffa7572632e2eaec964e ;;
  Darwin-x86_64) platform=darwin_x64; digest=6abc37df76f881cffae406aa2cec72bea6e6ae64b4e771b3ed21b4aac472ed10 ;;
  Linux-x86_64) platform=linux_x64; digest=efa407244e1ea8e35f582b8a42becdeac08bdead04f68eb752adda722d583c2a ;;
  Linux-aarch64) platform=linux_arm64; digest=bbb578b12a2f65d7082ab436abf37724232bc71d8a078e3c41336574420f1b48 ;;
  *) echo 'Run the scan on macOS or Linux with x64 or arm64.' >&2; exit 2 ;;
esac
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
asset="betterleaks_${version}_${platform}.tar.gz"
curl -fsSL --retry 2 --max-time 90 "https://github.com/betterleaks/betterleaks/releases/download/v$version/$asset" -o "$scratch/release"
(cd "$scratch" && printf '%s  release\n' "$digest" | shasum -a 256 -c - && tar -xzf release betterleaks)
scanner="$scratch/betterleaks"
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
