"""Fully procedural skin relief. Generated in rest UV space, then packed into the asset."""
import bpy
import numpy as np
from spine import L, BANDS, smooth

def texture(out,name,data,norm=False):
    height,width=data.shape[:2]
    im=bpy.data.images.new(name,width=width,height=height,alpha=False)
    if norm: im.colorspace_settings.name='Non-Color'
    rgba=np.ones((height,width,4),dtype=np.float32)
    rgba[:,:,:3]=data
    im.pixels.foreach_set(np.clip(rgba,0.,1.).ravel())
    im.file_format='PNG'; im.filepath_raw=str(out/(name+'.png'))
    im.save(); im.pack()
    return im

def noise(rng,U,V,n,m):
    x=U*n; y=V*m; a=x.astype(int)%n; b=y.astype(int)%m
    grid=rng.standard_normal((m,n),dtype=np.float32)
    r=smooth(x-np.floor(x)); s=smooth(y-np.floor(y))
    return (grid[b,a]*(1-r)+grid[b,(a+1)%n]*r)*(1-s)+(grid[(b+1)%m,a]*(1-r)+grid[(b+1)%m,(a+1)%n]*r)*s

def material(out):
    width,height=512,4096
    U=(np.arange(width,dtype=np.float32)[None,:]+.5)/width
    V=(np.arange(height,dtype=np.float32)[:,None]+.5)/height
    rng=np.random.default_rng(1405)
    low=noise(rng,U,V,8,66)
    medium=noise(rng,U,V,35,245)
    fine=noise(rng,U,V,116,764)
    grain=rng.standard_normal((height,width),dtype=np.float32)
    s=(V-.006)*L/.89
    a=2*np.pi*U
    gap=np.min(abs(s-BANDS.astype(np.float32)[None,:]),axis=1)[:,None]
    ring=smooth((.029-gap)/.008)
    belly=smooth((-np.sin(a)-.49)/.29)
    # Offset pebble rows, warping around the skin folds. No world-space texture sliding.
    y=s/.010+.20*low+.06*medium+.28*np.sin(6*a+s*22)
    x=U*34+.09*medium+.17*low+.25*np.cos(np.pi*y)
    pebble=(.5-.5*np.cos(2*np.pi*x))*(.5-.5*np.cos(2*np.pi*y))
    ridge=np.power(pebble+.01,.29)
    crease=(.5+.5*np.cos(2*np.pi*s/.038+.64*low+.4*medium+.38*np.sin(3*a)))**3
    tread=(.5-.5*np.cos(2*np.pi*s/.014+.28*low+.08*medium))
    horn=np.maximum(ring*(1-belly), (V>.91).astype(np.float32))
    worn=noise(rng,U,V,80,164)
    half=(.58*ridge-.38*crease+.10*medium+.053*fine+.021*grain)
    half=half*(1-belly)+belly*(.43*tread+.059*medium+.05*fine)
    relief=half*(1-horn)+horn*(.045*worn+.05*medium+.036*grain+.052*fine)
    dx=np.roll(relief,-1,axis=1)-np.roll(relief,1,axis=1)
    dy=np.roll(relief,-1,axis=0)-np.roll(relief,1,axis=0)
    normal=np.stack((-dx*1.04,-dy*.89,np.ones_like(dy)),axis=-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    pixels=.855+.092*low+.070*medium+.058*fine+.025*grain
    pixels+=(1-horn)*(1-belly)*(.22*(ridge-.6)-.21*crease)
    pixels=pixels*(1-horn)+horn*(.915+.035*low+.062*worn+.052*grain+.05*fine)
    tone=texture(out,'M5_Mottle',np.stack([pixels+.03*low,pixels,pixels-.02*low],axis=-1))
    norm=texture(out,'M5_Relief',normal*.5+.5,True)
    mat=bpy.data.materials.new('Petlya | Petrol hide and horn');mat.use_nodes=True
    nodes=mat.node_tree.nodes; links=mat.node_tree.links
    bs=nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value=.48
    bs.inputs['Specular IOR Level'].default_value=.32
    attr=nodes.new('ShaderNodeVertexColor');attr.layer_name='Pigment';attr.location=(-740,420)
    tex=nodes.new('ShaderNodeTexImage');tex.image=tone;tex.location=(-740,310)
    mul=nodes.new('ShaderNodeMix');mul.data_type='RGBA';mul.blend_type='MULTIPLY'
    mul.inputs['Factor'].default_value=1.;mul.location=(-400,310)
    links.new(tex.outputs['Color'],mul.inputs[6]);links.new(attr.outputs['Color'],mul.inputs[7])
    links.new(mul.outputs[2],bs.inputs['Base Color'])
    n=nodes.new('ShaderNodeTexImage');n.image=norm;n.location=(-740,-100)
    nm=nodes.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.93;nm.location=(-400,-140)
    links.new(n.outputs['Color'],nm.inputs['Color']);links.new(nm.outputs['Normal'],bs.inputs['Normal'])
    return mat
