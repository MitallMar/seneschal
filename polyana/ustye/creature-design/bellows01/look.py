"""Procedural materials in rest space and fixed M6 collar. No external textures."""
import bpy,numpy as np
from sac import *
from mathutils import Vector
def rgb(code):
    a=np.array([int(code[i:i+2],16)/255 for i in (0,2,4)])
    return (*((a+.055)/1.055)**2.4,1.)
def attr(mesh,name,values):
    a=mesh.attributes.new(name=name,type='FLOAT_VECTOR',domain='POINT')
    a.data.foreach_set("vector",np.asarray(values,dtype='f').ravel())
def coords(x):
    return np.column_stack((x@U,x@V,x@D))
def put_rest(ob,xyz,skin=False):
    pos=coords(xyz)
    if skin:
        # Parallel fascicles on the belly, fan out from the fixed attachment.
        rho=np.hypot(pos[:,0],pos[:,1])
        theta=np.arctan2(pos[:,1],pos[:,0])
        reach=pos[:,2]
        yaw=theta+.3*reach+.03*sin(theta*5+10*reach)+.06*sin(reach*12-theta)
        rad=.162+.23*rho
        rad*=sstep(rho/.148)
        fibers=np.column_stack([rad*cos(yaw),rad*sin(yaw),reach])
    else:fibers=pos
    attr(ob.data,'Rest',pos)
    attr(ob.data,'Strand',fibers)
def material(key,lo,mid,hi,rough):
    mat=bpy.data.materials.new(key)
    mat.diffuse_color=rgb(mid)
    mat.use_nodes=True
    nd=mat.node_tree.nodes
    nt=mat.node_tree
    nd.clear()
    def node(t,x,y):
        a=nd.new('ShaderNode'+t)
        a.location=(x,y)
        return a
    def connect(target,value):
        if isinstance(value,bpy.types.NodeSocket):nt.links.new(value,target)
        else:target.default_value=value
    def noise(v,s,detail,dist,x,y):
        a=node('TexNoise',x,y)
        connect(a.inputs['Vector'],v)
        a.inputs['Scale'].default_value=s
        a.inputs['Detail'].default_value=detail
        a.inputs['Roughness'].default_value=.61
        a.inputs['Distortion'].default_value=dist
        return a.outputs['Fac']
    def mulvec(v,sc,x,y):
        a=node('VectorMath',x,y)
        a.operation='MULTIPLY'
        connect(a.inputs[0],v)
        connect(a.inputs[1],sc)
        return a.outputs[0]
    def blend(a,b,w,x,y):
        u=node('Math',x,y);u.operation='MULTIPLY'
        connect(u.inputs[0],a);u.inputs[1].default_value=1-w
        n=node('Math',x,y-180);n.operation='MULTIPLY_ADD'
        connect(n.inputs[0],b);n.inputs[1].default_value=w
        connect(n.inputs[2],u.outputs[0])
        return n.outputs[0]
    def bump(v,distance,strength,x,y,normal=None):
        a=node('Bump',x,y)
        connect(a.inputs['Height'],v)
        a.inputs['Strength'].default_value=strength
        a.inputs['Distance'].default_value=distance
        if normal is not None:connect(a.inputs['Normal'],normal)
        return a.outputs[0]
    skin=key.startswith('Sac')
    rest=node('Attribute',-1350,400);rest.attribute_name='Rest'
    strand=node('Attribute',-1350,-40);strand.attribute_name='Strand'
    direction=mulvec(strand.outputs['Vector'],(1,1,.26) if skin else (.45,.45,1.),-1120,-45)
    slow=noise(rest.outputs['Vector'],11,4,.32,-850,490)
    line=noise(direction,146 if skin else 100,4.2,.37,-850,120)
    grain=noise(rest.outputs['Vector'],395 if skin else 290,2.4,.15,-850,-270)
    bands=blend(slow,line,.53 if skin else .35,-560,480)
    ramp=node('ValToRGB',-270,480)
    connect(ramp.inputs[0],bands)
    a,b=ramp.color_ramp.elements
    a.position=.29;a.color=rgb(lo)
    b.position=.70;b.color=rgb(hi)
    ramp.color_ramp.elements.new(.507).color=rgb(mid)
    broad=bump(line,.0027 if skin else .004,.39 if skin else .48,-450,-80)
    norm=bump(grain,.0012,.32,-240,-150,broad)
    p=node('BsdfPrincipled',100,380)
    connect(p.inputs['Base Color'],ramp.outputs[0])
    connect(p.inputs['Normal'],norm)
    p.inputs['Roughness'].default_value=rough
    p.inputs['Specular IOR Level'].default_value=.31 if skin else .29
    if skin:
        p.inputs['Coat Weight'].default_value=.025
        p.inputs['Coat Roughness'].default_value=.45
        p.inputs['Subsurface Weight'].default_value=.052
        p.inputs['Subsurface Scale'].default_value=.005
    out=node('OutputMaterial',480,380)
    connect(out.inputs['Surface'],p.outputs[0])
    return mat
def palette():
    return [material('Sac | Ox blood','621a25','a63e47','e77970',.58),
            material('Cornified mantle','5e422c','c09b77','fff1c8',.66),
            material('Stem | sinew','341e20','725042','a78a6d',.62),
            material('Weathered ivory','876452','dcbf98','fce8bb',.63)]
def join_profile(name,rows,mat,indices,wrap=False):
    n=len(rows[0]);m=len(rows)
    points=np.array(rows).reshape(-1,3)
    faces=[];indices_out=[]
    for j in range(m if wrap else m-1):
        for i in range(n):
            ip=(i+1)%n
            a=j*n;b=(j+1)%m*n
            faces.append((a+i,a+ip,b+ip,b+i))
            indices_out.append(indices[j])
    ob=as_mesh(name,points,faces)
    put_rest(ob,points)
    for ma in mat:ob.data.materials.append(ma)
    ob.data.polygons.foreach_set('material_index',np.array(indices_out,dtype='i'))
    mod=ob.modifiers.new('Rounded edges','SUBSURF')
    mod.levels=2;mod.render_levels=2
    return ob
def fixed_parts(mat):
    a=np.arange(128)*2*pi/128
    def ring(s,r):
        return np.asarray(s)[...,None]*D+np.asarray(r)[...,None]*(U*cos(a)[:,None]+V*sin(a)[:,None])
    lip=.009*cos(4*a+.56)+.008*sin(6*a-1.6)+.003*cos(9*a+.7)+.0023*sin(16*a)
    scallop=.005*cos(5*a+.6)+.003*sin(8*a)+.0015*sin(18*a+1.6)+.001*sin(35*a)
    # Sockets are independent of the animated mesh. Raised outer edge and concave lining.
    profile=[
        (-.157,.143,.0),(-.145,.162,.09),(-.114,.176,.09),(-.092,.178,.14),
        (-.077,.187,.20),(-.047,.195,.4),(-.027,.204,.65),(-.004,.212,.87),
        (.020,.220,.93),(.027,.222,1.),(.033,.219,1.),(.037,.213,1.),
        (.039,.204,1.),(.034,.199,1.),(.025,.196,.83),(.009,.186,.52),
        (-.004,.177,.30),(-.016,.156,.01),(-.026,.127,.0),(-.060,.127,.0),(-.12,.126,.0)]
    rows=[]
    for j,(s,r,k) in enumerate(profile):
        vv=sstep(min(j/5,(len(profile)-j)/6))
        flutes=(.006*cos(6*a-7*s)+.0025*sin(13*a-6*s)+.003*cos(4*a-4*s))*vv
        rows.append(ring(s+k*lip,r+k*scallop+flutes*(1-k*.7)))
    hood=join_profile('Gorget | fixed rim',rows,mat[1:],[1,1,1,1,0,0,0,0,0,2,2,2,2,2,0,0,1,1,1,1,1],True)
    stem=[]
    for t in np.linspace(0,1,46):
        k=1-t
        s=-.595+.57*t
        twist=a+.36*t+.2*sin(t*5)
        r=(.129+.039*sstep(k*5)+.028*k+
           (.013*sin(7*twist)+.009*cos(5*twist)+.006*sin(12*twist)+.002*sin(24*twist+4*t))*sstep(k*9))
        r*=.58+.42*sstep(t*6)
        stem.append(ring(s,r)-(.035*k*k)*U-.047*k*V)
    stem=join_profile('Mantle | stem',stem,[mat[2]],[0]*45)
    # Shell ridges overlap only on the stationary horn, away from moving flesh.
    scale=[]
    for j,(s,r) in enumerate([(-.26,.152),(-.249,.182),(-.216,.196),(-.177,.197),(-.14,.197),
                               (-.111,.199),(-.102,.202),(-.096,.195),(-.104,.181),(-.128,.162),
                               (-.158,.158),(-.222,.135)]):
        t=sstep(j/6)*sstep((12-j)/5)
        row=ring(s+(.02*cos(4*a-.7)+.013*sin(8*a))*t,r+.006*sin(7*a-.4)+.003*sin(14*a))
        scale.append(row-.008*V)
    base=join_profile('Crest | calcareous',scale,mat[1:],[1,1,1,0,0,0,2,0,1,1,1,1],True)
    shaft=[]
    for z in np.linspace(-.9,.85,120):
        th=a-.92*z+.20*cos(z*7+a)+.10*sin(3*a+.3*z)
        r=.209+.014*cos(6*th)+.012*sin(9*th-.4)+.0035*sin(22*th+4*z)
        r+=.031*cos(z*7.3-.9)+.005*sin(z*23+4*th)
        shaft.append(np.column_stack([-.368+.015*sin(z*4)+r*cos(a),
            .072+r*sin(a),np.full(len(a),z)]))
    trunk=join_profile('Body | fixed segment',shaft,[mat[2]],[0]*119)
    return [hood,stem,base,trunk]
