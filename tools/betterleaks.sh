# Shared installer for the staged, history and release scans.
# The caller owns the scan scope, the config and the exit status.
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
