#!/bin/bash
# bash make.sh 0.019 final   then: export_glb.py 1, 2, join (see its header)
cd "$(dirname "$0")"; mkdir -p parts draft
for p in aorta cava backvein pulveins ratrium lauricle ventricles; do OMP_NUM_THREADS=2 python sculpt.py $1 $p & done; wait
"/c/Program Files/Blender Foundation/Blender 4.5/blender.exe" -b -P build.py -- $2 2>&1 | grep -E 'PART|AO|Error|Traceback|line'
