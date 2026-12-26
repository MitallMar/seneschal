"""High resolution M2 sculpt from the unjoined cage; no external dependencies."""
from pathlib import Path
import bpy,sys
import numpy as np
from numpy import exp,sin,cos,sqrt,clip,pi
from time import perf_counter
t0=perf_counter()
def smooth(a,b,x):
    r=clip((x-a)/(b-a),0,1)
    return r*r*(3-2*r)

def g(x,c,w):
    return exp(-((x-c)/w)**2)

def band(x,c,w):
    return g(x,c,w)-.78*g(x,c-w*1.1,.55*w)

def turbulence(u,v,w):
    # Low-amplitude striations with varying local orientation.
    a=.7*sin(.25*w+.17*u)+.62*cos(.73*v-.39*u)
    return .52*sin(u+.48*v+a)*cos(.78*w-.17*v)+.28*sin(2.07*u-.72*v+a)*cos(1.7*w+v)+.2*sin(4.6*u+v-.34*w)*cos(w-.9*v)

def stroke(u,v,w):
    return turbulence(u,v,w)-.29*abs(turbulence(u*1.61,w*.74,v*1.36))

def getter(collection,prop,n=1,dtype='f'):
    arr=np.empty(len(collection)*n,dtype=dtype)
    collection.foreach_get(prop,arr)
    return arr.reshape((-1,n)) if n>1 else arr

def anatomy(name,xyz,norm,materials):
    # Signed local normal displacement in mm. Keep small embedded details,
    # contact soles and delicate edges independent of large anatomical strokes.
    x,y,z=xyz.T; nx,ny,nz=norm.T
    r=abs(x); lat=abs(nx)
    main=np.zeros_like(x); fine=np.zeros_like(x)
    if name=='Body':
        # Intercostals and oblique abdominal attachment, fading under shoulder.
        rbc=smooth(-134,32,y)*smooth(320,192,y)*g(z,717,150)*lat
        line=y-.43*(z-730)+.0018*(z-740)**2+5*sin(z*.014)
        main+=rbc*(2.45*sin(.116*line)-.78*cos(.232*line))
        main+=4.2*band(z,663-.40*y,24)*g(y,-13,145)*lat
        main-=2.2*band(z,709-.13*y,17)*g(y,-85,111)*lat
        main+=3.2*band(z,795+.17*y,30)*g(y,-47,210)*lat
        # Sternum, dewlap and throat folds.
        main+=4.4*g(r,32,28)*g(y,452,131)*smooth(-.08,-.85,nz)
        main-=2.0*g(r,0,9)*g(y,467,120)*smooth(-.08,-.85,nz)
        main+=5.2*g(y,559,175)*band(z,745+.54*(y-524),27)*lat
        main-=3.8*g(y,582,123)*band(z,701+.58*(y-529),21)*lat
        main+=3.4*g(y,607,115)*band(z,842+.18*(y-548),20)*lat
        main+=1.1*sin(.154*(y+.17*z-9*cos(r*.049)))*g(y,657,68)*smooth(-.1,-.84,nz)
        # Zygomatic plane, muzzle wrinkles and inner corner of the eye.
        main+=2.8*band(z,786+.21*(823-y),13)*g(y,831,39)*lat
        main+=3.6*g(y,785,29)*g(z,735,41)*lat
        main-=2.2*band(z,732+.38*(y-817),9)*g(y,817,37)*lat
        main+=1.9*band(z,837-.38*(y-858),12)*g(y,866,42)*lat
        main+=1.4*band(z,789-.33*(y-874),8)*g(y,867,27)*lat
        main+=1.5*band(z,757-.36*(y-918),6.3)*g(y,921,46)*lat
        main-=1.1*band(z,753-.49*(y-911),4.3)*g(y,887,44)*lat
        snarl=y+.43*(z-774)+4.0*cos(.042*z+.31)
        main+=g(y,936,38)*g(z,789,31)*(1.08*sin(.335*snarl)-.55*cos(.67*snarl))
        main+=1.7*band(r,22,10)*g(y,955,67)*smooth(.1,.8,nz)
        main+=.84*g(y,1008,42)*g(z,717,16)*sin(.37*y+1.15*cos(.4*z))*lat
        main-=1.0*g(y,932,114)*g(r,0,9)*smooth(.1,.8,nz)
        flow=z-.26*y-8*sin(y*.018+.6)
        fine+=1.7*stroke(flow*.139,x*.041,y*.035)+.39*stroke(flow*.39,x*.09,y*.102)
        neck=smooth(686,855,y)
        fine*=1-.62*neck
        fine+=.30*neck*turbulence(flow*.52,y*.36,r*.29)
        # The tail tip, oral rim, nose and ocular contact are protected.
        keep=smooth(-1135,-879,y)*smooth(1070,1025,y)
        keep*=1-.94*g(y,862,32)*g(z,812-.28*(y-864),17)
        keep*=1-.83*g(y,983,89)*smooth(-.15,-.94,nz)
        main*=keep;fine*=keep
    elif name in ['Fore','Hind']:
        outer=clip(nx*np.sign(x),0,1)
        if name=='Fore':
            # Deltoid, triceps, extensor group, carpal tendons.
            t=y-.62*(z-572)
            main+=5.1*band(t,324,32)*g(z,637,107)*outer
            main+=4.2*band(t,404,26)*g(z,610,108)*outer
            main+=3.8*band(y,322-.39*(z-761),37)*g(z,767,101)*outer
            main-=2.9*band(y,268-.35*(z-727),28)*g(z,720,105)*outer
            main+=4.2*g(y,492,48)*g(z,703,77)*outer
            main+=2.1*band(y,281-.62*(z-426),16)*g(z,391,79)*outer
            main+=2.2*band(y,228-.48*(z-417),12)*g(z,388,66)*outer
            main+=1.8*band(y,328-.55*(z-340),9)*g(z,291,80)*lat
            main+=1.5*g(z,172,26)*band(r,171,15)*abs(ny)
            flow=y+.51*z-1.11*np.maximum(z-529,0)
            low=406
        else:
            # Gluteus, quadriceps, biceps femoris, hock and Achilles.
            t=y+.68*(z-631)
            main+=5.9*band(t,-242,39)*g(z,701,147)*outer
            main+=4.4*band(t,-339,48)*g(z,692,127)*outer
            main-=4.2*band(y,-389-.36*(z-687),27)*g(z,691,126)*outer
            main+=4.5*band(y,-470-.28*(z-716),33)*g(z,734,115)*outer
            main+=3.3*band(y,-239-.59*(z-579),27)*g(z,586,99)*outer
            t=y-1.20*(z-413)
            main+=4.3*band(t,-442,23)*g(z,415,73)*lat
            main+=3.4*band(t,-376,32)*g(z,408,74)*lat
            main+=2.2*g(z,315,14)*g(y,-554,44)
            main+=1.7*band(y,-503-.30*(z-181),12)*g(z,218,58)*lat
            flow=y+.69*z-1.72*np.clip(z-295,0,222)-.92*np.minimum(z-295,0)
            low=-484
        forefoot=smooth(122,57,z)
        main+=1.7*cos(.15*(r-145))*g(z,103,30)*smooth(0,.8,ny)
        main+=1.1*band(y,low,16)*g(z,86,26)*outer
        main+=1.5*g(z,537,26)*sin(.162*z+.034*y)*smooth(-.2,.9,ny)
        fine=1.5*stroke(flow*.127,x*.059,z*.035)+.44*stroke(flow*.29,x*.09,z*.063)
        fine*=smooth(11,240,z)*(.84-.33*g(z,492,77))
        main*=smooth(14,79,z)
    elif name=='Plate':
        # Lamellar edge wear and striated keratin aligned with each blade.
        for mat,base,k,lo,hi in [('HornGold',1014,.32,95,636),('HornDark',834,.37,107,590),('HornLight',937,.39,58,507)]:
            use=materials(mat)
            if not np.any(use):continue
            u=(z+k*(y-324)-base)+.37*(r-200)-.00046*(y-410)**2
            flow=u+2.7*sin(.042*y+.012*u)+.96*sin(.079*y)
            d=smooth(lo+14,lo+79,y)*smooth(hi-15,hi-88,y)
            a=1.32*band(flow,1.8,14)+.82*band(flow,34,11)-.53*band(flow,-16,9)
            # Unequal recesses in the bevel, never applied to the needle tip.
            a-=1.2*g(y+u*.36,317+29*np.sign(x),9)*g(u,-27,22)
            a-=1.5*g(y-u*.38,393-9*np.sign(x),12)*g(u,43,23)
            main+=use*d*a
            fine+=use*d*(.68*stroke(flow*.20,y*.038,r*.056)+.34*stroke(flow*.43,y*.08,r*.06))
    elif name=='Ridge':
        main+=.87*g(r,0,14)*smooth(.1,.89,nz)*smooth(4,16,r)
        fine+=(.84*stroke(x*.23,y*.095,z*.11)+.24*stroke(x*.41,y*.23,z*.17))*smooth(6,16,r)
    elif name=='Ear':
        t=z+.63*y
        main+=1.5*band(t,1358,9)*g(y,720,56)*lat*smooth(803,765,y)
        fine+=.34*stroke(x*.34,y*.1,t*.29)*smooth(542,687,y)*smooth(803,765,y)
    elif name.startswith('Paw'):
        # Tendon grooves and shallow stripes on the claws.
        main+=.72*sin(z*.27+y*.11)*materials('SkinDark')*smooth(8,40,z)
        fine+=.24*stroke(x*.44,z*.36,y*.18)*smooth(6,23,z)
    elif name=='Head':
        main+=.62*band(r,39,9)*materials('Brow')*g(y,862,34)
        fine+=.37*stroke(r*.37,y*.108,z*.26)*materials('Brow')
        fine+=.15*stroke(z*.64,x*.53,y*.46)*materials('Nose')
        fine+=.092*stroke(x*.65,y*.62,z*.18)*materials('Fang')*smooth(590,629,z)
    elif name=='Jaw':
        main+=materials('Skin')*2.35*band(z,657-.37*(y-860),12)*g(y,865,68)*lat
        main-=materials('Tongue')*1.8*g(x,0,4)*g(y,934,73)
        fine+=.35*stroke(x*.23,z*.34,y*.16)*(1.-materials('Tooth'))
    return main,fine


def sculpt(obj,levels=3):
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    uvnames=[uv.name for uv in obj.data.uv_layers]
    mod=obj.modifiers.new('Limit surface','SUBSURF')
    mod.levels=levels
    mod.render_levels=levels
    mod.quality=4
    mod.uv_smooth='PRESERVE_BOUNDARIES'
    bpy.ops.object.modifier_apply(modifier=mod.name)
    me=obj.data
    assert [uv.name for uv in me.uv_layers]==uvnames
    xyz=getter(me.vertices,'co',3)*1000
    normals=getter(me.vertices,'normal',3)
    materials=getter(me.polygons,'material_index',1,'i')
    ids=getter(me.loops,'vertex_index',1,'i')
    vertmat=np.zeros(len(me.vertices),'i')
    vertmat[ids]=np.repeat(materials,getter(me.polygons,'loop_total',1,'i'))
    names={m.name:k for k,m in enumerate(me.materials)}
    def mask(name):return (vertmat==names.get(name,-1)).astype('f')
    part=obj.name.split('.')[0]
    main,fine=anatomy(part,xyz,normals,mask)
    # Limit displacement by the shortest nearby edge to protect small supports.
    edges=getter(me.edges,'vertices',2,'i')
    lengths=np.linalg.norm(xyz[edges[:,0]]-xyz[edges[:,1]],axis=1)
    local=np.full(len(xyz),1000,dtype='f')
    np.minimum.at(local,edges[:,0],lengths)
    np.minimum.at(local,edges[:,1],lengths)
    lim=np.minimum(7.,local*2**(levels-2)*.79)
    scale=np.minimum(1,lim/np.maximum(np.abs(main)+np.abs(fine),.001))
    main*=scale;fine*=scale
    disp=main+fine
    for name,value in [('Anatomy_mm',main),('Tool_mm',fine)]:
        me.attributes.new(name,type='FLOAT',domain='POINT').data.foreach_set('value',np.asarray(value,dtype='f'))
    me.attributes.new('BasisNormal',type='FLOAT_VECTOR',domain='POINT').data.foreach_set('vector',normals.ravel())
    xyz+=normals*disp[:,None]
    me.vertices.foreach_set('co',(xyz*.001).astype('f').ravel())
    me.update()
    assert np.isfinite(xyz).all() and xyz[:,2].min()>=-.0005
    print(obj.name,len(xyz),'peak mm',round(float(np.max(abs(disp))),3),uvnames,flush=True)
    obj.select_set(False)

def main():
    args=sys.argv[sys.argv.index('--')+1:]
    out=Path(args[0]).resolve()
    out.mkdir(parents=True,exist_ok=True)
    levels=int(args[1]) if len(args)>1 else 3
    bpy.ops.object.select_all(action='DESELECT')
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
    assert len(meshes)==16 and any(o.name=='Body' for o in meshes)
    for o in meshes:
        sculpt(o,levels)
    print('M2_SCULPT',levels,'triangles',sum(len(o.data.loop_triangles) for o in meshes),'seconds',round(perf_counter()-t0,1))
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Master.blend'),compress=True)
if __name__=='__main__':main()
