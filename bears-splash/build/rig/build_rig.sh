#!/usr/bin/env bash
# Rebuild bears-splash/rig/ (the cut-out bear parts) from the original artwork.
# Needs python3 with numpy, opencv-python and pillow.  Run from anywhere:
#   bash bears-splash/build/rig/build_rig.sh [workdir]
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
SPLASH=$(cd "$HERE/../.." && pwd)
ART="$SPLASH/../.claude/skills/grobe-bears/art/reference"
WORK=${1:-$(mktemp -d)}
mkdir -p "$WORK/parts"
python3 "$HERE/stageA.py" "$ART/waving-hello.jpg" "$WORK"                       # background removal, bear split
python3 "$HERE/stageB.py" "$WORK"                                                # part masks
python3 "$HERE/msarm.py" "$ART/model-sheet-papa.jpg" left "$WORK/ms-arm-papa.png"     # lowered arms
python3 "$HERE/msarm.py" "$ART/model-sheet-panda.jpg" right "$WORK/ms-arm-panda.png"
python3 "$HERE/stageC.py" "$WORK" "$WORK/parts"                                  # bake parts + rig.js
cp "$WORK"/parts/*.webp "$WORK"/parts/rig.js "$WORK"/parts/rig.json "$SPLASH/rig/"
echo "rig rebuilt in $SPLASH/rig (work files in $WORK)"
