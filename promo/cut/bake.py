import sys,os,math
D=os.getcwd();size,spp,thr=2600,4,4
import bpy
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene;S.render.engine='CYCLES';S.cycles.samples=spp;S.cycles.use_adaptive_sampling=False;S.cycles.use_denoising=True
S.cycles.max_bounces=2;S.cycles.diffuse_bounces=1;S.cycles.glossy_bounces=2;S.cycles.transmission_bounces=0;S.cycles.use_auto_tile=False;S.render.use_persistent_data=True;S.cycles.denoising_prefilter='FAST';S.cycles.caustics_reflective=S.cycles.caustics_refractive=False
S.render.resolution_x=S.render.resolution_y=size;S.render.threads_mode='FIXED';S.render.threads=thr;S.render.image_settings.file_format='PNG'
S.view_settings.view_transform='Standard'
def link(o): S.collection.objects.link(o);return o
def nodes(name):
    m=bpy.data.materials.new(name);m.use_nodes=True;return m,m.node_tree,m.node_tree.nodes['Principled BSDF']
def mat(name,col,met,rough,coat=0):
    m,_,p=nodes(name);p.inputs['Base Color'].default_value=(*col,1);p.inputs['Metallic'].default_value=met;p.inputs['Roughness'].default_value=rough;p.inputs['Coat Weight'].default_value=coat;return m
W=bpy.data.worlds.new('w');S.world=W;W.use_nodes=True;W.node_tree.nodes['Background'].inputs[0].default_value=(1,.95,.88,1);wn=W.node_tree.nodes;lp=wn.new('ShaderNodeLightPath');mr=wn.new('ShaderNodeMapRange');mr.inputs['To Min'].default_value=0;mr.inputs['To Max'].default_value=0;W.node_tree.links.new(lp.outputs['Is Glossy Ray'],mr.inputs[0]);W.node_tree.links.new(mr.outputs[0],wn['Background'].inputs[1])
# table: light oak, grain along y
bpy.ops.mesh.primitive_plane_add(size=14);tb=bpy.context.object
m,nt,p=nodes('wood');n=nt.nodes;l=nt.links;tc=n.new('ShaderNodeTexCoord')
def nz(sx,sy,scale,det,dist=0):
    mp=n.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(sx,sy,1);l.new(tc.outputs['Object'],mp.inputs[0]);q=n.new('ShaderNodeTexNoise');q.inputs['Scale'].default_value=scale;q.inputs['Detail'].default_value=det;q.inputs['Distortion'].default_value=dist;l.new(mp.outputs[0],q.inputs['Vector']);return q.outputs[0]
def mix(a,b,f):
    q=n.new('ShaderNodeMix');q.data_type='FLOAT';q.inputs['Factor'].default_value=f;l.new(a,q.inputs[2]);l.new(b,q.inputs[3]);return q.outputs[0]
v=mix(mix(nz(5,.28,1.5,4,.6),nz(26,.5,1.6,5),.42),nz(95,1.6,1.5,3),.22)
cr=n.new('ShaderNodeValToRGB');cr.color_ramp.elements[0].position=.36;cr.color_ramp.elements[0].color=(.50,.41,.32,1);cr.color_ramp.elements[1].position=.64;cr.color_ramp.elements[1].color=(.86,.78,.67,1);l.new(v,cr.inputs[0]);l.new(cr.outputs[0],p.inputs['Base Color'])
bp=n.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.10;bp.inputs['Distance'].default_value=.02;l.new(v,bp.inputs['Height']);l.new(bp.outputs[0],p.inputs['Normal']);l.new(cr.outputs[0],p.inputs['Emission Color']);p.inputs['Emission Strength'].default_value=1.;p.inputs['Base Color'].default_value=(0,0,0,1);nt.links.remove(p.inputs['Base Color'].links[0]);p.inputs['Specular IOR Level'].default_value=0;tb.data.materials.append(m)

cd=bpy.data.cameras.new('c');cd.type='ORTHO';cd.ortho_scale=5;c=link(bpy.data.objects.new('c',cd));c.location=(0,0,5);S.camera=c;S.cycles.use_denoising=False;S.cycles.samples=8;S.render.filepath=D+'/wood.png';bpy.ops.render.render(write_still=True)
