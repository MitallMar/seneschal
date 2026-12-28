"""Age and moisture in site coordinates. Shared by glTF and the Blender studio."""
import numpy as np
from pathlib import Path
from math import *
palette={
# set, physical repeat, linear pigment, roughness into texture, normal gain
'ash':('Block',2.55,(.378,.361,.357),1.0,.84),
'band':('Block',2.05,(.91,.786,.624),1.0,.69),
'trim':('Block',1.8,(.641,.569,.49),1.,.72),
'voussoir':('Block',2.13,(.547,.486,.438),1.,.89),
'step':('Block',2.31,(.55,.517,.49),.89,.77),
'pave':('Block',2.32,(.532,.503,.479),.91,.73),
'soil':('Loam',2.72,(.532,.41,.324),1.,.92),
'grit':('Rock',1.7,(.661,.534,.417),1.,.9),
'stone':('Rock',3.13,(.569,.529,.501),1.,.92),
'cliff':('Rock',5.40,(.241,.258,.291),.94,1.31),
'wet':('Rock',2.31,(.227,.235,.234),.43,1.04),
'calcite':('Salt',2.25,(.593,.549,.473),.67,1.18),
'lime':('Salt',1.83,(.513,.474,.424),.83,.78),
'water':('Stream',2.36,(.093,.261,.306),1.,.71),
'metal':('Rock',.81,(.41,.295,.185),.51,.39),
'gold':('Block',.83,(.734,.424,.13),.44,.37),
'bronze':('Patina',.62,(.728,.59,.429),.76,.58),
'seal':('Rock',1.45,(.14,.176,.162),.63,.65),
'dark':('Rock',1.33,(.072,.061,.053),.6,.47),
'fire':('Salt',1.,(1.,.57,.18),.9,.05),
'core':('Salt',1.,(1.,.69,.2),.9,.05),
'wool':('Loam',.52,(.19,.146,.094),.9,.61),
'cloak':('Loam',.52,(.102,.15,.167),.9,.61),
'wood':('Rock',.61,(.246,.143,.088),.96,.5)}
def normalize(a):
    return a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1.e-10)
def tint(k,v,val,ids):
    name,s,rgb,_,_=palette[k]
    x,y,z=v.T
    c=np.array(rgb,dtype='f')*(val**1.13)[:,None]
    tint=np.sin(ids*7.42)*.087+np.cos(ids*1.49)*.067
    noise=.46*np.sin(x*2.7+np.cos(y*7.33)+.7*z)+.27*np.cos(y*5.45+x*.41+z)+.21*np.cos(x*13.4-y*11)
    humid=np.clip((.38-z*.18+np.sin(x*1.22-y*.42)*.21+.19*noise),0,1)
    if k in ('cliff','stone','grit','wet'):
        layers=np.sin(x*2.13+y*1.37+z*6.53)+.53*np.sin(y*4.12-z*13.1)
        c*=(.92+.094*layers+.12*noise-humid*.13)[:,None]
        tint+=.076*np.sin(y*.74+.731*x+.38*z)
    if k in ('ash','band','pave','trim','step','voussoir'):
        run=np.maximum(0,(np.sin(x*9.74+y*7.5+.32*z)+np.cos(x*5.32-y*15+.12*z)+.35*noise-1.11))
        c*=(.97-.16*run-.18*humid+.065*noise)[:,None]
        tint+=.058*noise
    if k in ('ash','band','pave','step','voussoir','trim','cliff','stone'):
        streak=np.sin(18.5*x+8.8*y+.35*z+.57*noise)*.44+np.cos(8.7*x-2.8*y+.12*z)*.54+.51*noise
        stain=np.clip((streak-.22)*1.17,0,.81)
        stain*=.6+.4*np.cos(x*.94+y*1.05)
        c*=1.-stain[:,None]*np.array([.21,.23,.27])
        film=np.clip((np.sin(x*5.91+y*14.61+.62*z)+np.sin(y*3.1+x*2.7+.12*z)+.61*noise-1.11),0,1)*.52
        c+=film[:,None]*np.array([.19,.168,.126])
        if k in ('ash','band','trim'):
            copper=np.exp(-((y-31.86)**2*2.1))*np.maximum(0,np.cos((x-3.41)*1.32))**12*np.maximum(0,1-np.abs(z-3.71)*.81)
            c*=1-copper[:,None]*np.array([.4,.15,.23])
    if k=='soil':
        damp=np.clip(.86-.35*np.abs(x+12.65-.75*np.sin(.61*y)-.45*np.sin(1.19*y)),0,1)+.72*np.clip(1.-np.abs(y-6.1)*.52,0,1)
        grain=.45*np.sin(x*1.6+y*.63)+.4*np.sin(x*.74-y*1.1)
        c*=np.clip(.99+.22*noise+.23*grain-.47*damp,.33,1.48)[:,None]
        tint=grain*.16
    if k in ('calcite','lime'):
        c*=(.771+.187*noise+.112*np.sin(14.5*z+x+y)+.061*np.sin(32*x+44*y+z*2.3))[:,None]
    c[:,0]*=1+tint*.62;c[:,2]*=1-tint*.79
    return np.clip(c,0,1)
def projection(k,a,f,ids):
    # Box projection distinguishes the exposed bed faces from sawn and split sides.
    tri=a[f]
    n=normalize(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]))
    axis=np.argmax(np.abs(n),axis=1)
    if k in ['soil','water']:axis[:]=2
    uv=np.empty((len(f),3,2),'f')
    for j in range(3):
        q=axis==j
        if not q.any():continue
        uv[q]=tri[q][:,:,[1 if j==0 else 0,1 if j==2 else 2]]
        sign=-1 if j==1 else 1
        uv[q,:,0]*=np.where(n[q,j]*sign>0,1.,-1.)[:,None]
    uv/=palette[k][1]
    uv[:,:,0]+=(ids[f[:,0]]*.7261%1.)[:,None]
    uv[:,:,1]+=(ids[f[:,0]]*.2397%1.)[:,None]
    return uv
def shade_inputs(m,k,root):
    name,sz,color,rvalue,power=palette[k]
    node=m.node_tree.nodes.new;wire=m.node_tree.links.new
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.location=(55,180)
    m.node_tree.nodes.get('Material Output').location=(380,160)
    col=m.node_tree.nodes.get('Color Attribute')
    if not col:col=next(q for q in m.node_tree.nodes if q.type=='VERTEX_COLOR')
    col.location=(-717,201)
    import bpy
    def load(what,pos):
        img=bpy.data.images.load(str(root/'Source'/'Quarry'/f'{name}_{what}.jpg'),check_existing=True)
        if what!='Color':img.colorspace_settings.name='Non-Color'
        if not img.packed_file:img.pack()
        nd=node('ShaderNodeTexImage');nd.image=img;nd.location=pos
        return nd.outputs[0]
    mul=node('ShaderNodeMixRGB');mul.blend_type='MULTIPLY';mul.inputs[0].default_value=1;mul.location=(-300,328)
    wire(load('Color',(-720,540)),mul.inputs[1]);wire(col.outputs[0],mul.inputs[2])
    wire(mul.outputs[0],bs.inputs['Base Color'])
    nm=node('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=power;nm.location=(-282,-359)
    wire(load('Normal',(-720,-421)),nm.inputs['Color']);wire(nm.outputs[0],bs.inputs['Normal'])
    rough=node('ShaderNodeMath');rough.operation='MULTIPLY';rough.location=(-292,15);rough.inputs[1].default_value=rvalue
    wire(load('Rough',(-721,-91)),rough.inputs[0]);wire(rough.outputs[0],bs.inputs['Roughness'])
    if k in ('core','fire'):
        bs.inputs['Emission Color'].default_value=(1,.462,.056,1) if k=='core' else (1,.132,.007,1)
        bs.inputs['Emission Strength'].default_value=17 if k=='core' else 5.3
