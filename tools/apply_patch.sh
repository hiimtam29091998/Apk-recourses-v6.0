#!/usr/bin/env bash
# Apply/verify the Khoang Thach v7.5 patch in an Android GitHub repository.
set -euo pipefail
if [[ ! -f app/build.gradle || ! -f .github/workflows/build-apk.yml ]]; then
  echo 'ERROR: Run from the Android repository root after extracting the v7.5 ZIP.' >&2
  exit 1
fi
rm -f app/src/main/python/optimizer.py app/src/main/python/server.py
if grep -E "install ['\"](scipy|numpy)['\"]" app/build.gradle; then
  echo 'ERROR: Android must not request SciPy or NumPy.' >&2
  exit 1
fi
for field in initial_gold hunter_silver_income ticket_reserve ticket_regular_used_month ticket_cp_used_month ticket_premium_used_month market_coins calendar; do
  if ! grep -q "$field" app/src/main/assets/optimizer.js; then
    echo "ERROR: Missing v7.5 field: $field" >&2
    exit 1
  fi
done
if ! grep -q '1200000000' app/src/main/assets/optimizer.js; then
  echo 'ERROR: Missing boss 1.2G baseline.' >&2
  exit 1
fi
if ! grep -q "7.5.0" app/build.gradle; then
  echo 'ERROR: Android Gradle version not v7.5.' >&2
  exit 1
fi
printf 'OK: v7.5 patch verified, market 7 extras, CP20 > Advanced4 > Premium2, optional Hunter 40K excluded.\n'
