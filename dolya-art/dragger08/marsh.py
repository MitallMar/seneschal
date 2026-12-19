"""Small independent studio set for the tracks. No part of it is exported to GLB."""
from math import sin,cos,pi,sqrt,hypot,exp
from random import Random
import bpy
import body

def stage():
    rng=Random(708)
    col=bpy.data.collections.new("03 | Тянульный путь")
    bpy.context.scene.collection.children.link(col)
    def mesh(name,points,faces,paint,r=.63,spec=.26):
        g=bpy.data.meshes.new(name)
        g.from_pydata(points,[],faces);g.update()
        obj=bpy.data.objects.new(name,g)
        col.objects.link(obj)
        layer=g.color_attributes.new(name='Silt',type='BYTE_COLOR',domain='CORNER')
        for f,c in zip(g.polygons,paint):
            for i in f.loop_indices:layer.data[i].color_srgb=(*body.color(c),1)
        m=bpy.data.materials.new(name)
        bs=m.node_tree.nodes['Principled BSDF']
        vc=m.node_tree.nodes.new('ShaderNodeVertexColor');vc.layer_name='Silt'
        vc.location=(-420,320)
        m.node_tree.links.new(vc.outputs['Color'],bs.inputs['Base Color'])
        bs.inputs['Roughness'].default_value=r
        bs.inputs['Specular IOR Level'].default_value=spec
        g.materials.append(m)
        obj.hide_select=True
        obj.hide_set(True)
        return obj
    def rim(x,y):
        return 1-((x-.19)/2.49)**2-(y/1.62)**2+.052*cos(x*8+y*4)+.04*sin(18*y-x)+.03*sin(x*14-17*y)
    def track(x,y):
        dist=abs(abs(y+.044*sin(3*x))-.173)
        pulse=abs(((x+.015)% .29)-.145)
        return dist,hypot(dist*1.3,pulse*.68)
    def z(x,y):
        a,b=track(x,y)
        n=.009*sin(x*4+y*3)+.008*cos(y*14-x)+.007*cos(x*11-y*8)+.004*sin(39*y+14*x)
        m=n*(1-.65*body.sm((x-.5)*2))
        m+=body.sm((x+.85)/.42)*(.018*body.gauss((a-.084)/.031)-.013*body.gauss(a/.038)-.017*body.gauss(b/.039))
        puddle=body.sm((x+.72)*-3)
        m-=puddle*.026
        for sign in (-1,1):
            t=hypot((x+.964)*.86,y+sign*.82)
            m+=.045*body.gauss((t-.282)/.053)
            m+=.014*body.gauss((hypot(x-.65,y+.83*sign)-.255)/.048)
        return max(-.014,-.024+.059*body.sm(rim(x,y)*5)+m)
    v=[];fs=[];paint=[]
    water=[];reflect=[]
    width=188;height=134
    for j in range(height):
        for i in range(width):
            x=-2.46+i*.029+rng.uniform(-.006,.006)
            y=-1.93+j*.029+rng.uniform(-.006,.006)
            v.append((x,y,max(.0002,z(x,y)+rng.uniform(-.002,.002)) if rim(x,y)>.055 else z(x,y)))
    for j in range(height-1):
        for i in range(width-1):
            k=j*width+i
            x,y,h=v[k]
            if rim(x,y)<-.11:continue
            a,b=track(x,y)
            face=(k,k+1,k+width+1,k+width)
            fs.append(face)
            c=body.blend('402b24','81603e',body.sm((h+.005)*14))
            c=body.blend(c,'3b241b',.80*body.gauss(a/.046)*body.sm((x+.85)/.42))
            c=body.blend(c,'a98355',.33*(1-body.sm(rim(x,y)*4)))
            paint.append(body.tint(c,rng.uniform(.91,1.08)))
            if x<-.48 and rim(x,y)>.25:
                water.append(face)
                reflect.append(body.tint('533929',rng.uniform(.98,1.025)))
    mesh("Alluvium",v,fs,paint,.47,.25)
    mesh("Mudwater",[(x,y,.011+.0011*sin(33*x+25*y)+.0005*cos(y*49-x*28)) for x,y,h in v],
         water,reflect,.205,.39)
    deco=body.Drawing()
    for i in range(188):
        x=rng.uniform(-2.04,2.52);y=rng.uniform(-1.6,1.6)
        a,b=track(x,y)
        if rim(x,y)<-.07 or a<.119 or (abs(y)<1.07 and abs(x)<1.32):continue
        size=.021+.096*rng.random()**3
        near=abs(x-.64)<.39 and abs(abs(y)-.85)<.51
        h=z(x,y)
        col0=rng.choice(['544435','493324','715538','755235','352c25','8a765e'])
        if near: continue
        deco.oval('shale',(x,y,max(.002,h)),(size,size*rng.uniform(.44,1),size*rng.uniform(.245,.73)),
                  lambda j,k:body.tint(col0,rng.uniform(.86,1.08)),n=6,m=4)
    for x,y,high in [(1.48,.91,.24),(-1.82,.024,.094),(1.803,-.675,.127),(-.39,-1.365,.068)]:
        for i in range(7):
            a=2*pi*rng.random()
            qx=x+.05*cos(a);qy=y+.04*sin(a);base=z(qx,qy)
            h=high*(.56+.61*rng.random())
            b=rng.uniform(.035,.124)
            deco.swept('reed',[(qx,qy,base-.027,.013,.008),
                   (qx+.23*b*cos(a),qy+.23*b*sin(a),base+.55*h,.016,.005),
                   (qx+b*cos(a),qy+b*sin(a),base+h,.001,.001)],
                   rng.choice(['818044','777344','4e552a','a28a41']),n=4,up=(1,0,0))
    mesh("Shale and reeds",deco.v,deco.f,deco.paint)
    return col
