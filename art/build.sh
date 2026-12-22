#!/usr/bin/env bash
# Rebuild assets from source, in parallel: ./art/build.sh cindle mossprig explorer env ...   (BLENDER overrides the binary)
cd "$(dirname "$0")/scripts" || exit 1
B="${BLENDER:-$(echo "$(pwd)"/../../../tools/blender/*/blender.exe)}"
one() {
  s=$SECONDS; f=$1; case $1 in explorer|maren|tobin) f=human; export MW_WHO=$1;; esac
  "$B" -b --python-exit-code 1 -P "$f.py" > "/tmp/mw_$1.log" 2>&1; r=$?
  echo "$1 exit=$r $((SECONDS-s))s"; awk '/^EXPORT|Error|error|Traceback|File "|assert/' "/tmp/mw_$1.log" | tail -15
}
for n in "$@"; do one "$n" & done; wait
