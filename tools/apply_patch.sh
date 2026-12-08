#!/usr/bin/env bash
# Run inside the root of your existing Android repository,
# after extracting KhoangThach_v7_3_PATCH_GitHub.zip.
set -euo pipefail
if [[ ! -f app/build.gradle || ! -f .github/workflows/build-apk.yml ]]; then
  echo 'ERROR: Run from the Android repository root after unzip.' >&2
  exit 1
fi
rm -f app/src/main/python/optimizer.py app/src/main/python/server.py
# SciPy reference code is now under reference/ and is NOT part of Android.
if grep -E "install ['\"](scipy|numpy)['\"]" app/build.gradle; then
  echo 'ERROR: Android build.gradle still requests SciPy or NumPy.' >&2
  exit 1
fi
printf 'OK: Android runtime uses HiGHS WASM; Python reporting is independent of SciPy.\n'

if ! grep -q "initial_gold" app/src/main/assets/optimizer.js; then echo "Missing gold inventory support" >&2; exit 1; fi

# Reject an incomplete or outdated version of the application.
if ! grep -q 'hunter_cycle_start' app/src/main/assets/optimizer.js; then echo 'Missing v7.3 Hunter cycle support' >&2; exit 1; fi
if ! grep -q 'hunter_silver_income' app/src/main/assets/optimizer.js; then echo 'Missing v7.3 Hunter task silver support' >&2; exit 1; fi
if ! grep -q '1200000000' app/src/main/assets/optimizer.js; then echo 'Missing 1.2G boss baseline' >&2; exit 1; fi
echo 'OK: v7.3 Hunter and boss changes are in the source.'
