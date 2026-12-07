#!/usr/bin/env bash
# Run inside the root of your existing Android repository,
# after extracting KhoangThach_v7_2_PATCH_GitHub.zip.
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
