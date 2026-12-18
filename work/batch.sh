#!/usr/bin/env bash
# R2 batch driver: bash work/batch.sh "STEP STEP ..." ; each STEP is one of
#   inst:APK:PKG (fresh install: uninstall first)   up:APK (in-place update)   run:RUN:ACTION:PKG[:full-pre|full-post]
set -u
cd /e/DF
export MSYS_NO_PATHCONV=1 PYTHONIOENCODING=utf-8
S="adb -s 127.0.0.1:16384"
for step in $1; do
  IFS=: read -r kind a b c d <<< "$step"
  case $kind in
    inst) $S uninstall "$b" >/dev/null 2>&1; $S install "apks/$a" >/dev/null || { echo "INSTALL FAILED $a"; exit 1; }
          echo "$(date -u +%FT%TZ) fresh install $a";;
    up)   $S install -r "apks/$a" >/dev/null || { echo "UPDATE FAILED $a"; exit 1; }
          echo "$(date -u +%FT%TZ) in-place update $a";;
    run)  flag=""; [ -n "${d:-}" ] && flag="--$d"
          python work/r2.py "$a" "$b" "$c" $flag > "work/log_$a.txt" 2>&1 || { echo "RUN FAILED $a"; tail -5 "work/log_$a.txt"; exit 1; }
          echo "$(date -u +%FT%TZ) run $a ok: $(grep -m1 "^$a:" "work/log_$a.txt")";;
  esac
done
echo BATCH DONE
