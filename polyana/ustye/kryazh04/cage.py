"""Ring cage fitted to the envelope. Continuous torso/limbs. Every section has a local owner."""
from body import *
import trimesh
from scipy import sparse
from scipy.interpolate import PchipInterpolator

# x,z of outer and inner line, longitudinal centre, half-depth, inclination, upper/lower/foot weights
# The inner surface takes the short path around a bent elbow.
FRONT=np.array([
 [1.255,1.994,1.115,.892,-.959,.532, .012,.25,.00,.00],
 [1.403,1.86,1.176,.915,-.976,.479,-.015,.484,.01,.00],
 [1.581,1.747,1.22,.937,-.992,.435,-.035,.673,.053,.00],
 [1.758,1.595,1.247,.952,-.986,.398,-.084,.811,.134,.00],
 [1.916,1.454,1.288,.923,-1.001,.379,-.095,.713,.281,.00],
 [2.023,1.313,1.317,.872,-1.047,.375,-.119,.574,.426,.00],
 [2.084,1.184,1.327,.821,-1.097,.386,-.122,.435,.565,.00],
 [2.105,1.073,1.326,.760,-1.143,.399,-.135,.306,.694,.00],
 [2.086,.929,1.310,.682,-1.201,.383,-.112,.185,.815,.00],
 [2.034,.819,1.292,.598,-1.266,.352,-.104,.097,.893,.01],
 [1.966,.698,1.289,.511,-1.327,.314,-.098,.039,.890,.071],
 [1.895,.583,1.288,.432,-1.378,.304,-.069,.012,.807,.181],
 [1.845,.476,1.305,.387,-1.415,.277,-.046,0,.626,.374],
 [1.831,.423,1.306,.343,-1.429,.269,-.034,0,.522,.478],
 [1.827,.376,1.299,.301,-1.452,.275,-.029,0,.406,.594],
 [1.857,.323,1.278,.273,-1.489,.298,-.031,0,.222,.778],
 [1.897,.268,1.244,.228,-1.526,.322,-.031,0,.075,.925],
 [1.928,.218,1.214,.176,-1.553,.341,-.021,0,.00,1],
 [1.945,.162,1.207,.141,-1.559,.348,-.012,0,.00,1],
 [1.942,.101,1.206,.092,-1.549,.339,-.003,0,.00,1],
 [1.917,.044,1.224,.043,-1.526,.322,0,0,.00,1],
 [1.874,.003,1.258,.003,-1.52,.291,0,0,.00,1],
 [1.8,0,1.342,0,-1.516,.215,0,0,.00,1],
 [1.677,0,1.464,0,-1.517,.121,0,0,.00,1]])
HIND=np.array([
 [.884,1.57,.294,.762,.923,.389,.036,.13,.0,.00],
 [.969,1.454,.334,.705,.924,.361,.026,.29,.00,.00],
 [1.039,1.32,.366,.663,.93,.335,.014,.468,.025,.00],
 [1.063,1.224,.387,.632,.951,.323,.037,.575,.09,.00],
 [1.071,1.125,.405,.61,.981,.316,.048,.604,.19,.00],
 [1.048,1.045,.425,.588,1.034,.304,.071,.541,.334,.00],
 [1.007,.939,.439,.569,1.098,.298,.092,.454,.48,.00],
 [.938,.829,.45,.548,1.168,.288,.106,.315,.668,.00],
 [.876,.713,.45,.521,1.247,.271,.082,.177,.797,.026],
 [.824,.615,.437,.488,1.314,.243,.059,.089,.836,.075],
 [.775,.535,.429,.452,1.363,.215,.038,.024,.819,.157],
 [.742,.461,.424,.401,1.39,.191,-.015,.00,.698,.302],
 [.726,.398,.424,.342,1.394,.167,-.009,0,.53,.47],
 [.738,.336,.417,.294,1.381,.172,-.008,0,.365,.635],
 [.745,.284,.409,.245,1.356,.185,.016,0,.21,.79],
 [.777,.212,.382,.195,1.325,.212,.015,0,.054,.946],
 [.807,.157,.368,.131,1.294,.211,.008,0,0,1],
 [.824,.105,.357,.094,1.275,.221,.008,0,0,1],
 [.822,.058,.356,.051,1.271,.212,.002,0,0,1],
 [.782,.01,.385,.01,1.263,.187,0,0,0,1],
 [.729,0,.447,0,1.257,.155,0,0,0,1],
 [.659,0,.514,0,1.254,.075,0,0,0,1]])

# count 56. Clockwise from the spine on the animal's left. Cut out real shoulder sockets.
N=56
REGIONS=[(-1.55,-.365,7,21),(.422,1.338,9,25)]


def cage(names):
    pts=[]; weights=[]; faces=[]; zones=[]
    def add(p,values,zone):
        w=np.zeros(len(names))
        for k,v in values.items():
            w[names.index(k)]=v
        w/=w.sum()
        idx=len(pts)
        pts.append(p);weights.append(w);zones.append(zone)
        return idx
    def connect(first,second):
        assert len(first)==len(second)
        for i,k in enumerate(first):
            j=(i+1)%len(first)
            faces.append([first[i],first[j],second[j],second[i]])
    station=np.array([[-2.218,.33,.222,.327,0,.35],[-2.126,.678,.186,.455,.015,.35],
                      [-2.022,.849,.182,.721,.064,.413],[-1.913,.996,.194,1.078,.115,.41],
                      [-1.822,1.048,.208,1.462,.221,.417],[-1.73,1.089,.232,1.728,.389,.423],
                      [-1.612,1.13,.263,2.033,.565,.452]])
    # Side elevation calibrated vertically, allowance for subdivision at each ridge.
    back=np.array([[-1.388,1.201,.323,2.385,.728,.456],[-1.16,1.236,.312,2.601,.815,.486],
                   [-.942,1.218,.297,2.671,.832,.503],[-.732,1.132,.293,2.632,.774,.479],
                   [-.524,1.018,.327,2.52,.633,.403],[-.27,.905,.424,2.204,.438,.392],
                   [.011,.833,.557,2.031,.179,.34],[.23,.795,.619,2.058,.09,.328],
                   [.495,.784,.733,2.112,.032,.311],[.711,.771,.762,2.156,.009,.275],
                   [.894,.752,.774,2.135,.002,.25],[1.046,.725,.814,2.072,.0,.22],
                   [1.213,.663,.884,1.97,.0,.26]])
    end=np.array([[1.303,.558,1.028,1.876,.00,.232],[1.365,.443,1.169,1.814,.0,.22],
        [1.409,.34,1.277,1.799,0.,.20],[1.45,.254,1.376,1.78,0,.2],[1.5,.195,1.441,1.768,0,.2],
        [1.595,.099,1.598,1.79,0,.2],[1.684,.032,1.71,1.794,0.,.2]])
    table=np.concatenate((station,back,end))
    prof=PchipInterpolator(table[:,0],table[:,1:])
    yy=np.r_[station[:6,0],np.linspace(-1.55,-.365,11),np.linspace(-.365,.422,8)[1:],
             np.linspace(.422,1.338,11)[1:],end[1:,0]]
    openings=[]
    for lo,hi,j0,j1 in REGIONS:
        k0,k1=[int(np.where(abs(yy-y)<1.e-6)[0][0]) for y in [lo,hi]]
        openings.extend([(k0,k1,j0,j1,1),(k0,k1,N-j1,N-j0,-1)])
    body={}
    for i,y in enumerate(yy):
        width,bot,top,dip,span=prof(y)
        for j in range(N):
            t=2*np.pi*j/N
            r=np.sin(t)
            x=r*width
            zhi=top-dip*np.exp(-(x/span)**2)
            v=np.cos(t)
            z0=np.sqrt(max(0.,1.-abs(r)**(2.84 if v>=0 else 2.23)))*np.sign(v)
            z=.5*(zhi+bot)+.5*(zhi-bot)*z0
            x+=.073*smooth((y-1.334)/.31)
            shift=.019*np.sin(y*5.+.3)*np.sin(2*t)*smooth((1.38-y)/.32)
            x+=.016*np.sin(7*y+.41)*np.cos(t)*smooth((1.32-y)/.462)
            z+=.018*np.sin(10*y+1.)*np.sin(t)+.008*np.sin(6*t+y)
            tail=smooth((y-1.26)/.298)
            hip=smooth((y+.196)/.554)
            skull=smooth((-y-.856)/.856)
            wt={"hips":hip*(1-tail),"tail":tail,"wedge":skull,"chest":max(0.,1.-hip-skull)}
            body[i,j]=add([x,y+shift,z],wt,0)
    for i in range(len(yy)-1):
        for j in range(N):
            if any(k0<=i<k1 and j0<=j<j1 for k0,k1,j0,j1,side in openings):
                continue
            faces.append([body[i,j],body[i,(j+1)%N],body[i+1,(j+1)%N],body[i+1,j]])
    for i in [0,len(yy)-1]:
        faces.append([body[i,j] for j in range(N)])
    for number,(k0,k1,A,B,side) in enumerate(openings):
        front=number<2
        j0,j1=(A,B) if side==1 else (N-B,N-A)
        coords=([(k,j0) for k in range(k0,k1)]+[(k1,j) for j in range(j0,j1)]+
                [(k,j1) for k in range(k1,k0,-1)]+[(k0,j) for j in range(j1,j0,-1)])
        ring=[body[i,(side*j)%N] for i,j in coords]
        label=("L" if side==1 else "R")+("1" if front else "2")
        parent="chest" if front else "hips"
        stem=np.mean(np.array(pts)[ring],axis=0)
        angles=2*np.pi*(np.arange(len(ring))-(k1-k0)*.5)/len(ring)
        for index,(xo,zo,xi,zi,yc,depth,tilt,up,lo,foot) in enumerate(FRONT if front else HIND):
            next_ring=[]
            for n,theta in enumerate(angles):
                # Bulge the outer flexors and taper the inner crease as it approaches the body.
                t=np.cos(theta)
                s=np.sin(theta)
                x=xi+(xo-xi)*(.5+.5*t)
                z=zi+(zo-zi)*(.5+.5*t)
                y=yc+s*depth
                z+=s*tilt
                if front:
                    u=smooth((1.68-z)/1.32)
                    y+=.347+.146*smooth((.79-z)/.41)+.082*smooth((z-.85)/.692)
                    z-=.208*(1.-t)*.5*smooth((z-.21)/.634)
                    y+=s*(.061+.04*t)*smooth((z-.46)/.67)-.093*s*smooth((.45-z)/.21)
                    y-=.131*np.exp(-((z-.65)/.256)**2)
                    y+=.091*np.sin(theta-.7)*np.exp(-((z-1.42)/.303)**2)
                    x+=.083*smooth((.46-z)/.374)*t
                    z+=.116*smooth((z-.93)/.84)*(.55+.45*t)
                else:
                    y+=.026+.037*s
                    x+=side*.009+.105*smooth((.91-z)/.646)
                phase=index*.39 if front else index*.52
                life=smooth((z-.11)/.34)
                muscle=.011*np.sin(3*theta+phase)+.008*np.cos(5*theta-phase*.38)+.005*np.sin(7*theta+.2*side)
                x+=life*((x-.5*(xi+xo))*muscle+.009*np.sin(phase*1.7+side))
                z+=life*(.012*np.cos(3*theta+phase+side*.21)+.012*side*np.sin(phase))
                y+=life*(s*depth*muscle-.008*side*np.cos(phase*.82))
                wt={parent:max(0.,1-up-lo-foot),"upper."+label:up,"lower."+label:lo,"foot."+label:foot}
                pos=np.array([side*x,y,max(z,0.)])
                next_ring.append(add(pos,wt,number+1))
            connect(ring,next_ring)
            ring=next_ring
        faces.append(ring)
    return np.array(pts),faces,np.array(weights),np.array(zones)


def subdiv(p,polys,weights,zone):
    # Catmull-Clark once, shared edges across the trunk-to-limb transition.
    edge_ids={}
    neigh=[]
    new=[]
    rings=[[] for _ in p]
    corners=[]
    for k,face in enumerate(polys):
        edges=[]
        for i,x in enumerate(face):
            y=face[(i+1)%len(face)]
            key=tuple(sorted((x,y)))
            if key not in edge_ids:
                edge_ids[key]=len(edge_ids);neigh.append([])
            e=edge_ids[key]
            edges.append(e)
            neigh[e].append(k)
            rings[x].append((y,k))
        corners.append(edges)
    n=len(p);ne=len(edge_ids)
    assert all(len(a)==2 for a in neigh)
    v=np.c_[p,weights,zone]
    face_points=np.asarray([v[f].mean(0) for f in polys])
    quads=[]
    for k,(face,edges) in enumerate(zip(polys,corners)):
        for i,x in enumerate(face):
            quads.append([x,n+edges[i],n+ne+k,n+edges[i-1]])
    E=np.array(list(edge_ids))
    mids=(v[E].sum(1)+face_points[np.array(neigh)].sum(1))*.25
    # Every old vertex has as many incident edges as incident faces.
    for a in rings:
        a.clear()
    for (a,b),e in edge_ids.items():
        rings[a].append(b)
        rings[b].append(a)
    F=[[] for _ in p]
    for k,f in enumerate(polys):
        for a in f:F[a].append(k)
    old=v.copy()
    for i,(r,f) in enumerate(zip(rings,F)):
        if r:
            assert len(r)==len(f)
            old[i]=(face_points[f].mean(0)+v[r].mean(0)+(len(f)-2)*v[i])/len(f)
    data=np.vstack((old,mids,face_points))
    used,q=np.unique(np.array(quads).ravel(),return_inverse=True)
    data=data[used]
    return data[:,:3],q.reshape(-1,4),data[:,3:-1],data[:,-1]


def triangles(quads):
    a,b,c,d=quads.T
    return np.concatenate([np.stack((a,b,c),1),np.stack((a,c,d),1)])


def relax(p,poly,count,strength):
    pairs=np.array([(f[i],f[i-1]) for f in poly for i in range(len(f))])
    L=sparse.csr_matrix((np.ones(len(pairs)),pairs.T),shape=(len(p),len(p)))
    L=L+L.T
    deg=np.asarray(L.sum(1)).ravel()
    L=sparse.diags(1./np.maximum(1.,deg))@L
    amp=np.full(len(p),strength)
    amp[(p[:,2]<.33)|(p[:,1]<-1.74)|(deg==0)]=0
    amp*=.32+.68*smooth((abs(p[:,0])-.14)/.52)
    v=p.copy()
    for _ in range(count):
        v+=(L@v-v)*amp[:,None]
    return v


def build(names):
    points,poly,w,tags=cage(names)
    points=relax(points,poly,7,.38)
    p,q,w,z=subdiv(points,poly,w,tags)
    f=triangles(q)
    mesh=trimesh.Trimesh(p,f,process=False)
    require(mesh.euler_number==2 and mesh.is_watertight,"cage topology")
    mesh.fix_normals()
    w[w<.0005]=0.
    w/=w.sum(1,keepdims=True)
    return p,np.asarray(mesh.faces),w,q,z
