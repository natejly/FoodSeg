#!/usr/bin/env bash
# FoodScan capture app: first build on the Mac (see capture-app/FIRST_BUILD.md).
#
#   ./scripts/build_mac.sh                 prerequisite checks, xcodegen, compile for a generic iOS device (no signing, no phone needed)
#   ./scripts/build_mac.sh --core-tests    the same, preceded by the 29 CoverageCore tests on macOS (about 1 minute)
#   ./scripts/build_mac.sh --check-only    prerequisite checks only
#   ./scripts/build_mac.sh --skip-generate reuse the existing FoodScan.xcodeproj (do not run xcodegen)
#   ./scripts/build_mac.sh --clean         delete build/ first
#
# Run it from anywhere; it works on the capture-app folder it lives in. Logs: capture-app/build/logs/<step>_<time>.log
# (build/ is gitignored). If a step fails, send the log file whose path is printed in red.
# FOODSCAN_SKIP_OS_CHECK=1 lets the script run on Linux with stub tools (used only to test the script itself).
set -u -o pipefail

HERE="$(cd "$(dirname "$0")/.." && pwd)"          # .../capture-app
LOGDIR="$HERE/build/logs"
DERIVED="$HERE/build/DerivedData"
STAMP="$(date +%Y%m%d_%H%M%S)"
CORE_TESTS=0; CHECK_ONLY=0; SKIP_GEN=0; CLEAN=0
for a in "$@"; do
  case "$a" in
    --core-tests) CORE_TESTS=1 ;;
    --check-only) CHECK_ONLY=1 ;;
    --skip-generate) SKIP_GEN=1 ;;
    --clean) CLEAN=1 ;;
    -h|--help) sed -n '2,12p' "$0"; exit 0 ;;
    *) echo "unknown option $a (see --help)"; exit 2 ;;
  esac
done

if [ -t 1 ]; then RED=$'\033[31m'; GRN=$'\033[32m'; YEL=$'\033[33m'; BLD=$'\033[1m'; OFF=$'\033[0m'; else RED=; GRN=; YEL=; BLD=; OFF=; fi
ok()   { echo "${GRN}ok${OFF}    $*"; }
warn() { echo "${YEL}warn${OFF}  $*"; }
die()  { echo "${RED}FAIL${OFF}  $*" >&2; exit 1; }
step() { echo; echo "${BLD}== $*${OFF}"; }

[ "$CLEAN" = 1 ] && { rm -rf "$HERE/build"; ok "removed build/"; }
mkdir -p "$LOGDIR"

# ---------------------------------------------------------------------------------------------------------------- 1. prerequisites
step "1. Prerequisites"
if [ "$(uname)" != "Darwin" ] && [ "${FOODSCAN_SKIP_OS_CHECK:-0}" != "1" ]; then
  die "this script needs a Mac with Xcode (uname says $(uname))"
fi
[ -f "$HERE/project.yml" ] || die "project.yml not found next to scripts/: copy the whole capture-app folder (see FIRST_BUILD.md step 1)"
[ -d "$HERE/Sources/Coverage" ] && [ -d "$HERE/Sources/CoverageUI" ] || die "Sources/Coverage or Sources/CoverageUI missing: the copy of capture-app is incomplete or too old"
ok "capture-app folder: $HERE"

command -v xcodebuild >/dev/null 2>&1 || die "xcodebuild not found: install Xcode from the App Store, open it once, accept the licence, then: sudo xcode-select -s /Applications/Xcode.app"
XCV="$(xcodebuild -version 2>&1 | tr '\n' ' ')"
case "$XCV" in *"Xcode "*) ok "$XCV" ;; *) die "xcodebuild is not usable: $XCV (run: sudo xcodebuild -license accept; sudo xcode-select -s /Applications/Xcode.app)" ;; esac

SDKV="$(xcrun --sdk iphoneos --show-sdk-version 2>/dev/null || true)"
[ -n "$SDKV" ] || die "no iOS SDK: Xcode > Settings > Components (or Platforms) > install the iOS platform"
ok "iOS SDK $SDKV"

if command -v xcodegen >/dev/null 2>&1; then ok "xcodegen $(xcodegen --version 2>&1 | head -1)"
else die "xcodegen not found: brew install xcodegen   (Homebrew: https://brew.sh)"; fi

if command -v swift >/dev/null 2>&1; then ok "swift $(swift --version 2>&1 | head -1)"; else warn "swift not on PATH (only needed for --core-tests)"; fi
df -k "$HERE" 2>/dev/null | awk 'NR==2 { if ($4 < 3*1024*1024) print "WARN free disk under 3 GB" }' | grep -q WARN && warn "less than 3 GB free on this disk (DerivedData needs about 1 GB)"

if [ "$CHECK_ONLY" = 1 ]; then echo; ok "prerequisites fine"; exit 0; fi

# ---------------------------------------------------------------------------------------------------------------- 2. optional core tests
if [ "$CORE_TESTS" = 1 ]; then
  step "2. CoverageCore tests on this Mac (platform-independent core, same files the app compiles)"
  command -v swift >/dev/null 2>&1 || die "--core-tests needs swift (comes with Xcode: xcode-select -s /Applications/Xcode.app)"
  CLOG="$LOGDIR/coretests_$STAMP.log"
  ( cd "$HERE/CoverageCore" && swift test -c release -Xswiftc -enable-testing ) >"$CLOG" 2>&1
  RC=$?
  SUMMARY="$(grep -E "Executed [0-9]+ tests" "$CLOG" | tail -1)"
  if [ $RC -ne 0 ]; then
    grep -E "error:|failed" "$CLOG" | sort -u | head -20
    die "CoverageCore tests failed (exit $RC). Send: $CLOG"
  fi
  ok "$SUMMARY   (expected: Executed 29 tests, with 0 failures)"
fi

# ---------------------------------------------------------------------------------------------------------------- 3. xcodegen
step "3. xcodegen generate"
if [ "$SKIP_GEN" = 1 ]; then warn "skipped (--skip-generate): using the existing FoodScan.xcodeproj"
else
  GLOG="$LOGDIR/xcodegen_$STAMP.log"
  ( cd "$HERE" && xcodegen generate ) >"$GLOG" 2>&1 || { tail -20 "$GLOG"; die "xcodegen failed. Send: $GLOG"; }
  ok "FoodScan.xcodeproj regenerated"
fi
PBX="$HERE/FoodScan.xcodeproj/project.pbxproj"
[ -f "$PBX" ] || die "FoodScan.xcodeproj/project.pbxproj missing after xcodegen"
for f in CoverageController.swift CoverageViews.swift CoverageEngine.swift CoverageGuideMode.swift; do
  grep -q "$f" "$PBX" || die "$f is not in project.pbxproj: the committed project is stale; run without --skip-generate"
done
ok "project lists the Coverage and CoverageUI sources"

# ---------------------------------------------------------------------------------------------------------------- 4. compile
step "4. xcodebuild: compile for a generic iOS device, signing disabled (no phone needed; shows compile errors)"
BLOG="$LOGDIR/xcodebuild_$STAMP.log"
echo "log: $BLOG   (a first build takes 2-5 minutes)"
( cd "$HERE" && xcodebuild -project FoodScan.xcodeproj -scheme FoodScan -configuration Debug \
    -destination 'generic/platform=iOS' -derivedDataPath "$DERIVED" \
    CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO CODE_SIGN_IDENTITY="" build ) >"$BLOG" 2>&1
RC=$?
NERR="$(grep -c " error: " "$BLOG" || true)"
if [ $RC -ne 0 ] || grep -q "BUILD FAILED" "$BLOG"; then
  echo
  echo "${RED}Compile errors (first 30 distinct):${OFF}"
  grep -E " error: " "$BLOG" | sed -e "s|$HERE/||" | sort -u | head -30
  echo
  echo "${RED}BUILD FAILED${OFF} (xcodebuild exit $RC, $NERR error lines)."
  echo "${RED}Send this file back: $BLOG${OFF}"
  echo "(copy to the Linux machine:  scp \"$BLOG\" nate@sliger-ubuntu:/home/nate/data/foodseg_main/realkit/ )"
  exit 1
fi
grep -q "BUILD SUCCEEDED" "$BLOG" || { echo "${RED}no 'BUILD SUCCEEDED' line in $BLOG${OFF}"; exit 1; }
NWARN="$(grep -c " warning: " "$BLOG" || true)"
ok "BUILD SUCCEEDED ($NWARN warning lines in $BLOG; warnings are fine)"

# ---------------------------------------------------------------------------------------------------------------- 5. what to do next
cat <<NEXT

${BLD}== 5. Run it on the iPhone (Xcode, about 10 minutes the first time)${OFF}
  1. iPhone: Settings > Privacy & Security > Developer Mode > on (the phone restarts). Plug it in, unlock, tap Trust.
  2. open "$HERE/FoodScan.xcodeproj"
  3. Xcode: target FoodScan > Signing & Capabilities: Team = your Apple ID team (project.yml sets UV86XJ3JV5), "Automatically manage signing" on.
  4. Top bar: pick your iPhone as the run destination (not a simulator: LiDAR and ARKit depth need the device), press Cmd-R.
  5. First launch: iPhone Settings > General > VPN & Device Management > your developer certificate > Trust, then open the app and allow the camera.
  6. In the app, rear LiDAR mode: the scan screen shows a three-way switch  Guided | Free scan | Off  above the name field.
     Smoke test (docs/COVERAGE_UI.md section 7): Off = nothing drawn; Free scan = nothing drawn, "free scan" tag by the stop button;
     Guided = ring + coloured points on the food. Record one short scan in each mode and look at meta.json ("guideMode").
  7. Copy the scans off the phone: see FIRST_BUILD.md step 6.

Log of this run: $BLOG
NEXT
