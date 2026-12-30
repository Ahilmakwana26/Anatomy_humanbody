#!/bin/bash
# bash cut_look.sh <workdir>  -> pair.png (front and 40 degrees)
B="/c/Program Files/Blender Foundation/Blender 4.5/blender.exe"
for y in 0 40; do "$B" -b -P cut_view.py -- $1 $1/view.png $y 2>&1 | grep -E 'Error|line' & done; wait
PYTHONPATH="../.libs" python -c "
import sys;from PIL import Image
o=Image.new('RGB',(2000,1000))
for i,k in enumerate((0,40)):o.paste(Image.open(f'{sys.argv[1]}/view_{k}.png'),(i*1000,0))
o.save(sys.argv[1]+'/pair.png')" $1
