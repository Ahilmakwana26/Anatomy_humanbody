#!/bin/bash
# bash draft.sh <step> <outdir> [skip-tree]   sculpts everything and renders check pictures
cd "$(dirname "$0")"; B="/c/Program Files/Blender Foundation/Blender 4.5/blender.exe"; O=$2; mkdir -p "$O"
[ -z "$3" ] && { python tree.py || exit 1; }
for p in RightUpper RightMiddle RightLower LeftUpper LeftLower "Trachea Vessels"; do OMP_NUM_THREADS=2 python sculpt.py $1 $p & done; wait
for p in RightUpper_cut RightMiddle_cut RightLower_cut LeftUpper_cut LeftLower_cut; do OMP_NUM_THREADS=2 python sculpt.py $1 $p & done; wait
L="RightUpper RightMiddle RightLower LeftUpper LeftLower Trachea Artery Vein"
r(){ "$B" -b -P view.py -- "$O/$1.png" $2 900 ${@:3} 2>&1 | grep -E "Error|line"; }
r front 0 $L & r side -55 $L & r tree 0 tree Trachea & wait
r cut 0 RightUpper_cut RightMiddle_cut RightLower_cut LeftUpper_cut LeftLower_cut Trachea tree & r medial 80 LeftUpper LeftLower Trachea Artery Vein & r apart 0 RightMiddle LeftLower & wait
