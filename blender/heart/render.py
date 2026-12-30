"""blender -b Heart.blend -P render.py -- <angle> <file> <size>"""
import bpy,sys,math,os
from mathutils import Vector as V
a,f,n=sys.argv[-3:];s=bpy.context.scene;c=s.camera;q=math.radians(float(a))
c.location=(-math.sin(q)*9.6,-math.cos(q)*9.6,.35);c.rotation_euler=(V((0,0,-.1))-c.location).to_track_quat('-Z','Y').to_euler()
s.render.resolution_x=s.render.resolution_y=int(n);s.cycles.samples=40
s.render.filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)),f);bpy.ops.render.render(write_still=True)
