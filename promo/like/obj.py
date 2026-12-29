# usage: obj.py heart|gold first last  -> transparent PNG sequences
import bpy,sys,math
from mathutils import Vector
import os;HERE='/tmp/claude-0/s/838404106459/scratchpad/like'
kind,a,b=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene;S.render.engine='CYCLES';S.cycles.samples=32;S.cycles.use_denoising=True
S.render.film_transparent=True;S.render.image_settings.file_format='PNG';S.render.image_settings.color_mode='RGBA'
S.view_settings.view_transform='Standard';S.render.threads_mode='FIXED';S.render.threads=2
W=bpy.data.worlds.new('w');S.world=W;W.use_nodes=True;W.node_tree.nodes['Background'].inputs[0].default_value=(.02,.02,.035,1)
def mat(col,met,rough,coat=0,emi=0):
    m=bpy.data.materials.new('m');m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value=(*col,1);p.inputs['Metallic'].default_value=met;p.inputs['Roughness'].default_value=rough
    p.inputs['Coat Weight'].default_value=coat;p.inputs['Coat Roughness'].default_value=.04
    if emi: p.inputs['Emission Color'].default_value=(*col,1);p.inputs['Emission Strength'].default_value=emi
    return m
def area(loc,size,e,col,sy=None):
    l=bpy.data.lights.new('a','AREA');l.energy=e;l.color=col;l.size=size
    if sy: l.shape='RECTANGLE';l.size_y=sy
    o=bpy.data.objects.new('a',l);S.collection.objects.link(o);o.location=loc
    o.rotation_euler=(-Vector(loc)).to_track_quat('-Z','Y').to_euler();return o
cam=bpy.data.cameras.new('c');cam.type='ORTHO';C=bpy.data.objects.new('c',cam);S.collection.objects.link(C);C.location=(0,-10,0);C.rotation_euler=(math.pi/2,0,0);S.camera=C
if kind=='heart':
    import numpy as np
    d=np.load(HERE+'/heart.npz');me=bpy.data.meshes.new('h');me.from_pydata(d['v'].tolist(),[],d['f'].tolist());me.shade_smooth();o=bpy.data.objects.new('h',me);S.collection.objects.link(o)
    sm=o.modifiers.new('s','SMOOTH');sm.factor=.5;sm.iterations=2
    me.materials.append(mat((.95,.012,.12),0,.22,1,.12));me.materials[0].node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value=.15
    cam.ortho_scale=2.5;S.render.resolution_x=S.render.resolution_y=760
    area((-3,-5,4.5),2.6,520,(1,.95,.95));area((4,-2,1.5),1.2,260,(.55,.45,1),4);area((-4,1.5,-1),1.2,240,(1,.35,.75),4);area((0,-5,-5),4,22,(1,.5,.3))
    for f in range(a,b):
        o.rotation_euler=(math.radians(-4),0,math.radians(-28+56*f/24))
        S.render.filepath=f'//h/{f:03d}.png';S.render.filepath=HERE+f'/h/{f:03d}.png';bpy.ops.render.render(write_still=True)
else:
    font=bpy.data.fonts.load(HERE+'/../axil/baloo800.ttf')
    g=mat((1,.5,.09),1,.2,.3);xs={'2':0}
    txt='d'
    def T(b,x):
        c=bpy.data.curves.new('t','FONT');c.body=b;c.font=font;c.size=2.35;c.extrude=.16;c.bevel_depth=.06;c.bevel_resolution=5;c.space_character=1.07
        o=bpy.data.objects.new('t',c);S.collection.objects.link(o);c.materials.append(g);o.rotation_euler=(math.pi/2,0,0);o.location=(x,0,-.7);return o
    a1=T('2',-2.5);a2=T('27',.28);bpy.context.view_layer.update()
    print('DIM',[tuple(round(q,2) for q in (o.location.x+min(v[0] for v in o.bound_box),o.location.x+max(v[0] for v in o.bound_box))) for o in (a1,a2)])
    W.node_tree.nodes['Background'].inputs[0].default_value=(.3,.24,.2,1)
    area((0,-9,2.5),7,170,(1,.9,.75),3)
    cam.ortho_scale=5.2;S.render.resolution_x=1300;S.render.resolution_y=560
    area((0,-4,5),6,420,(1,.93,.8),1);area((-6,-3,0),1,200,(1,.5,.75),4);area((6,-3,-1),1,200,(.5,.6,1),4);area((0,-6,-4),7,120,(1,.7,.4),1)
    sw=area((0,-5,1),.5,70,(1,1,1),5)
    for f in range(a,b):
        x=-9+18*f/24;sw.location=(x,-4,1.5);sw.rotation_euler=(-Vector(sw.location)).to_track_quat('-Z','Y').to_euler()
        S.render.filepath=HERE+f'/g/{txt}_{f:03d}.png';bpy.ops.render.render(write_still=True)
