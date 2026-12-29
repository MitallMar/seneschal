"""Run in Blender background with a fresh file. Solve actual Blender Cloth pressure."""
import bpy,sys,json,time,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sac import *
import argparse
def get_config():
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('trial')
    for key,val in dict(n=56,m=23,warm=36,end=END,quality=6,last=0,
            scale=2.,elastic=28.,shear=10.,bend=.65,damp=8.,mass=.075,
            drag=2.,gravity=.18,p0=0.,p1=1.,p2=-.6,factor=1.,selfgap=.004,
            stroke=0.,pin=0.,rate=1.,cap=0,emit=0,pre=0.,shrink=0.,grow=0.,
            rails=0,indent=.038,spacing=2,rad=.165,reach=.99,dynamic=0,relax=.045,
            no_pressure=0).items():
        p.add_argument('--'+key,type=type(val),default=val)
    return p.parse_args(sys.argv[sys.argv.index('--')+1:])
def run(c):
    start=time.perf_counter()
    dest=c.folder/c.trial
    dest.mkdir(parents=True,exist_ok=False)
    (dest/'settings.json').write_text(json.dumps({k:v for k,v in vars(c).items() if k!='folder'},indent=2))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.fps=FPS
    s.frame_start=1
    s.frame_end=c.end+1+c.warm
    n,m=c.n,c.m
    faces=face_list(n,m)
    tri=tris(faces)
    x=surface(n,m)
    ref=metrics(x,tri)
    ob=as_mesh('B | pressure',x*c.scale,faces)
    bpy.context.view_layer.objects.active=ob
    ob.select_set(True)
    fixed=ob.vertex_groups.new(name="socket")
    fixed.add([*range(n),n*m+1],1.,'REPLACE')
    if c.pin:
        for i in range(1,m):
            fixed.add(list(range(i*n,(i+1)*n)),c.pin*float(sstep((i/m-.28)/.68)),'REPLACE')
    if c.stroke:
        # Actuate a small muscle patch at the distal pole, not the free walls.
        fixed.add([n*m],1.,'REPLACE')
        ob.shape_key_add(name="Basis")
        k=ob.shape_key_add(name="Retraction")
        k.slider_min=-2.
        shifted=x.copy()
        for i in range(m-c.cap,m):
            ids=list(range(i*n,(i+1)*n))
            fixed.add(ids,1.,'REPLACE')
            shifted[ids]-=D*c.stroke
        shifted[-2]-=D*c.stroke
        if c.rails:
            # Thin lines of attachment to longitudinal muscle bands. Free cloth in between.
            up=x.copy()
            up[-2]+=(c.pre*D)
            for i in range(m-c.cap,m):
                up[i*n:(i+1)*n]+=c.pre*D
            for j in range(c.rails):
                for i in range(2,min(m-max(3,c.cap+1),int(m*c.reach)),c.spacing):
                    u=i/m
                    p=i*n+int(round((j+.48)*n/c.rails-.8*u+.28*sin(3*j)))%n
                    fixed.add([p],1.,'REPLACE')
                    a=(p%n)*2*pi/n
                    tang=U*cos(a)+V*sin(a)
                    for target,L,R,dr in ((shifted,L0-c.stroke,c.rad,c.indent),(up,L0+c.pre,.232,.0)):
                        phi=np.arcsin(RIM/R)
                        b=phi+(pi-phi)*u
                        z=L*(cos(phi)-cos(b))/(1+cos(phi))
                        r=R*sin(b)*(1-.05*sin(a)**2)-dr*(sin(u*pi)**.85)*(.9+.12*cos(5*j+u))
                        target[p]=D*z+tang*r-.009*sin(u*pi)**2*U
            k2=ob.shape_key_add(name="Expansion")
            k2.data.foreach_set('co',(up*c.scale).astype('f').ravel())
            setkeys(k2,'value',[(f+c.warm+1,ease(f)[0]) for f in range(c.end+1)])
        if c.dynamic:
            # Alternative: shorten longitudinal spring rest lengths. No animated pleats.
            up=x.copy()
            shifted=x.copy()
            for delta,target,spread in [(c.pre,up,0.),(-c.stroke,shifted,c.relax)]:
                ax=x@D
                scale=np.clip(ax/L0,0.,1.)
                target+=scale[:,None]*delta*D
                target-=(x-ax[:,None]*D)*(spread*sstep(scale/.26))[:,None]
            k2=ob.shape_key_add(name="Fill length")
            k2.data.foreach_set('co',(up*c.scale).astype('f').ravel())
            setkeys(k2,'value',[(f+c.warm+1,ease(f)[0]) for f in range(c.end+1)])
        k.data.foreach_set('co',(shifted*c.scale).astype('f').ravel())
        def retract(f):
            a,b=ease(f)
            return b if c.rails or c.dynamic else b-a*c.pre/c.stroke
        setkeys(k,'value',[(f+c.warm+1,retract(f)) for f in range(c.end+1)])
        anime_linear(ob.data.shape_keys)
    mod=ob.modifiers.new('Pressure | live','CLOTH')
    mod.point_cache.frame_start=1
    mod.point_cache.frame_end=s.frame_end
    cs=mod.settings
    cs.use_dynamic_mesh=bool(c.dynamic)
    cs.vertex_group_mass=fixed.name
    cs.effector_weights.gravity=c.gravity
    cs.quality=c.quality
    cs.time_scale=c.rate
    cs.mass=c.mass
    cs.tension_stiffness=c.elastic
    cs.compression_stiffness=c.elastic
    cs.shear_stiffness=c.shear
    cs.bending_stiffness=c.bend
    cs.tension_damping=c.damp
    cs.compression_damping=c.damp
    cs.shear_damping=c.damp
    cs.bending_damping=min(c.damp/4,5.)
    cs.air_damping=c.drag
    cs.use_pressure=not bool(c.no_pressure)
    cs.use_pressure_volume=True
    cs.target_volume=ref['volume']*c.scale**3
    cs.pressure_factor=c.factor
    cc=mod.collision_settings
    cc.use_collision=False
    cc.use_self_collision=c.selfgap>0
    if cc.use_self_collision:
        cc.self_distance_min=c.selfgap*c.scale
        cc.collision_quality=3
        cc.self_friction=2.
    def pressure(f):
        a,b=ease(f)
        return c.p0+(c.p1-c.p0)*a+(c.p2-c.p0)*b
    setkeys(cs,"uniform_pressure_force",[(f+c.warm+1,pressure(f)) for f in range(c.end+1)])
    if c.shrink or c.grow:
        setkeys(cs,"shrink_min",[(f+c.warm+1,c.shrink*ease(f)[1]-c.grow*ease(f)[0]+.00001) for f in range(c.end+1)])
    anime_linear(ob)
    s.frame_set(1)
    if c.emit:
        s.unit_settings.scale_length=1/c.scale
        bpy.ops.wm.save_as_mainfile(filepath=str(dest/'Pressure-driver.blend'),compress=True)
    seq=[]; stats=[]
    print('REST',ref,flush=True)
    for i in range(1,s.frame_end+1):
        f=i-1-c.warm
        s.frame_set(i)
        dg=bpy.context.evaluated_depsgraph_get()
        q=verts(ob.evaluated_get(dg).data).astype(float)/c.scale
        d=metrics(q,tri)
        d.update(f=f,pressure=float(cs.uniform_pressure_force),tip=float(q[-2]@D),
            slip=float(np.linalg.norm(q[:n]-x[:n],axis=1).max()))
        stats.append(d)
        if f>=0:seq.append(q)
        if f in (-c.warm,-10,0,38,76,108,138,153,162,168,174,186,198,219,252,c.end):
            print('%4d p%6.2f L%.3f W%.3f V%.3f S%.4f tip%.3f %.1fs' % (f,d['pressure'],d['extent'],d['width'],d['volume'],d['area'],d['tip'],time.perf_counter()-start),flush=True)
        if not (np.all(np.isfinite(q)) and np.abs(q).max()<1.2):
            print('Instability at',f,flush=True)
            break
    np.savez_compressed(dest/'solution.npz',xyz=np.array(seq,dtype='f'),n=n,m=m)
    (dest/'trace.json').write_text(json.dumps(dict(seconds=time.perf_counter()-start,measure=stats)))
    print('solved',len(seq),flush=True)
if __name__=='__main__':run(get_config())
