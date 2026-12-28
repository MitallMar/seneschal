"""Calcareous crusts. Unite the sheets and local nodules into an eroded surface.
Separate sheets without an upstand tend to look like cut lengths of plank."""
from earth import *
from scipy.ndimage import gaussian_filter
from skimage.measure import marching_cubes
def shell(points, widths, normal, resolution, target, tone):
    if target>10000:
        widths=np.array(widths)*.81
    if target<7000:
        widths=np.array(widths)*.72
    origin=np.min(points,axis=0)-[max(widths)*.81+.7,max(widths)*.81+.7,1.3]
    extent=np.max(points,axis=0)+[max(widths)*.81+.7,max(widths)*.81+.7,1.24]-origin
    cells=np.ceil(extent/resolution).astype(int)+2
    field=np.zeros(cells,dtype='f')
    def ball(x,y,z,rx,ry,rz):
        c=(np.array((x,y,z))-origin)/resolution
        r=np.array((rx,ry,rz))/resolution
        x0,y0,z0=np.maximum(0,(c-r-1).astype(int))
        x1,y1,z1=np.minimum(cells,np.ceil(c+r+1).astype(int))
        if x1<=x0 or y1<=y0 or z1<=z0:return
        xx,yy,zz=np.ogrid[x0:x1,y0:y1,z0:z1]
        q=((xx-c[0])/r[0])**2+((yy-c[1])/r[1])**2+((zz-c[2])/r[2])**2
        a=field[x0:x1,y0:y1,z0:z1]
        np.maximum(a,1-q,out=a)
    g=random.Random(30185+target)
    normal=np.array(normal)
    axis=np.array([-normal[1],normal[0]])
    for idx,(p,q) in enumerate(zip(points,points[1:])):
        p=np.array(p);q=np.array(q)
        n=max(3,round(np.linalg.norm(p-q)/(resolution*1.63)))
        for j in range(n):
            t=j/n;time=idx+t
            pt=p*(1-t)+q*t
            w=(widths[idx]*(1-t)+widths[idx+1]*t)
            m=max(6,round(max(widths)*.5/resolution))
            for i in range(-m,m+1):
                s=i/m;flute=cos(17.3*s+1.6*sin(time*1.74+s))*.071+cos(57*s+2.6*sin(time*1.13))*.037
                fm=w*.5*(1+.077*cos(time*2.7+.51)+.035*sin(time*11.3))
                fac=1-.32*abs(s)
                x,y=pt[:2]+axis*s*fm+normal*((flute+.08*sin(time*3.1+s))*.71*min(1,w)+(.08-.33*s*s)*min(1,w))
                z=pt[2]+.051*sin(17*s+time*3.7)
                r=(.052+.099*min(w,2.4))*fac
                ball(x,y,z,r,r,r*1.26)
                if i%2==0:
                    xx,yy=(x,y)+normal*(r*.87+flute*min(1,w))
                    ball(xx,yy,z,r*.44,r*.44,r*1.52)
                if g.random()<.023:
                    rr=g.uniform(.52,1.17)*r
                    xx,yy=(x,y)+normal*(r*.81)
                    ball(xx,yy,z,rr,rr,rr*g.uniform(.85,1.65))
    field=gaussian_filter(field,.83)
    p,f,_,_=marching_cubes(field,.203,allow_degenerate=False,gradient_direction='ascent')
    # Preserve the rippled silhouette while reducing sub-pixel tessellation.
    p,f=fs.simplify(p,f.astype('i'),target_count=min(target,len(f)-10),agg=5)
    p=p*resolution+origin
    x,y,z=p.T
    normal_ripple=np.sin(18.9*x+14.1*y+.62*z)*.016+.021*np.cos(4*x-7*y+z*1.7)+.007*np.sin(45*x+37*y+.8*z)
    p[:,:2]+=normal_ripple[:,None]*normal[None,:]
    if np.sum(np.einsum('ij,ij->i',p[f[:,0]],np.cross(p[f[:,1]],p[f[:,2]])))<0:f=f[:,::-1]
    add('calcite',p,f,tone)
def cascade():
    shell([(-14.97,21.13,13.01),(-14.29,20.53,10.36),(-13.87,20.47,8.77),(-13.11,19.92,8.09),
            (-12.49,19.62,7.27),(-12.56,19.11,6.11),(-12.62,18.86,5.08),(-12.5,18.52,4.44),
            (-12.77,17.41,3.54),(-12.92,16.91,2.74),(-13.19,16.51,1.04),(-13.19,16.38,.29)],
           [2.4,1.82,2.37,2.6,2.73,2.45,2.26,2.61,3.08,3.21,3.79,4.41],(.69,-.725),.052,29400,1.)
    shell([(-12.46,19.85,7.83),(-12.11,19.74,7.55),(-11.98,19.16,7.04),(-11.94,19.07,5.81),
            (-11.6,18.96,5.14),(-11.36,18.57,4.48),(-11.42,18.44,3.63),(-11.59,18.12,2.9),(-11.22,17.51,1.44)],
           [.33,.74,1.21,.88,1.12,1.,.77,1.37,2.11],(.67,-.741),.036,14780,.93)
    shell([(-13.27,18.15,4.23),(-13.64,16.84,3.77),(-13.57,16.02,2.72),(-13.23,15.46,2.03),(-12.96,15.29,.89),(-12.89,14.57,.14)],
           [1.32,1.41,1.36,1.74,2.09,2.52],(.95,-.31),.041,9410,.81)
    shell([(6.88,23.22,6.53),(6.96,22.98,6.31),(7.02,22.96,5.62),(6.97,22.98,4.41),(6.95,22.78,4.21),(7.06,22.89,3.71),(7.06,22.91,2.28)],
           [.12,.21,.23,.26,.33,.2,.58],(.27,-.96),.029,6210,.67)
    shell([(-3.39,32.27,6.83),(-3.41,31.98,6.82),(-3.47,31.97,5.42),(-3.36,31.97,4.13),(-3.43,31.74,4.11),(-3.46,31.84,2.37)],
           [.19,.33,.24,.34,.28,.66],(0,-1),.027,5710,.72)
