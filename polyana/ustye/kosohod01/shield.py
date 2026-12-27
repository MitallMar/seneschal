"""Broken bedding planes, a dipped brow, two inlaid seams. One closed carapace."""
from stone import *

def crown(s):
    # Ordered left to right across the brow, then round the flanks to the back.
    # Final column chooses the ridge that receives the fracture.
    rocks=np.array([
    [-327,-222,313,0],[-259,-278,306,0],[-226,-279,311,0],
    [-181,-309,302,1],[-149,-314,301,1],[-128,-325,299,1],
    [-84,-329,294,1],[-67,-313,300,1],[-37,-333,291,2],
    [24,-345,283,2],[77,-329,294,2],[83,-320,299,2],[108,-328,300,3],
    [184,-311,301,3],[225,-279,302,3],[257,-275,305,4],
    [308,-237,315,4],[365,-185,318,4],[363,-155,316,5],
    [412,-104,308,5],[436,-43,314,5],[430,21,308,5],
    [414,30,309,6],[428,68,314,6],[395,158,305,6],[360,174,314,6],
    [328,224,315,7],[254,269,310,7],[213,274,319,7],
    [207,284,311,7],[109,310,303,8],[42,306,314,8],
    [-7,318,311,8],[-95,304,314,9],[-121,289,317,9],
    [-188,286,309,9],[-260,249,317,10],[-279,225,323,10],
    [-303,227,320,10],[-368,164,309,10],[-407,108,308,11],[-407,75,314,11],
    [-436,34,315,11],[-433,-48,316,11],[-416,-64,322,12],
    [-419,-103,318,12],[-380,-169,313,12],[-340,-193,321,0]],float)
    ridge=np.array([[-292,-135,367],[-175,-202,382],[-28,-246,348],[145,-219,360],
                    [246,-174,385],[349,-43,368],[288,121,378],[230,197,360],
                    [100,249,344],[-108,222,381],[-232,174,391],[-338,44,373],[-277,-54,406]],float)
    peak=np.array([[-166,-26,432],[-94,-99,419],[39,-113,404],[208,-35,392],
                   [140,92,421],[-14,147,453],[-142,130,440],[-213,77,423]],float)
    cap=V(-62,77,460)
    if s.hook:
        # A distinct water-worn edge, the same base and protected facial landmarks.
        rocks[16:47,2]+=5*np.cos(np.arange(31)*.72)
        ridge[4:12,2]+=np.array([-8,-10,8,7,11,0,6,-5])
        peak[5]=[-16,145,440]
        cap=V(-79,57,460)
    # Spalled leading edge and offset shoulder. Keep an unbroken visor over both eyes.
    rocks[:,:2]+=np.array([
        [-9,12],[0,9],[3,15],[-11,-11],[-8,-12],[-5,-20],[0,-30],
        [-1,-17],[-14,-18],[4,-23],[5,-38],[9,-27],[12,-24],[27,-19],[16,-1],[15,1],
        [0,6],[12,-8],[-18,4],[12,-16],[0,-5],[0,-2],[-29,3],[-1,8],
        [0,2],[-14,-12],[4,9],[1,8],[-8,-6],[-44,9],[14,2],[6,-12],
        [-15,-5],[-3,1],[9,-11],[-5,4],[-14,5],[-4,-13],[-4,-9],
        [9,-3],[-6,7],[20,-1],[-1,5],[0,-8],[13,3],[-7,-1],[-14,-5],[-25,12]])
    rocks[:16,2]+=np.array([14,12,22,17,14,9,10,8,2,-1,8,12,15,7,5,15])
    rocks[16:,2]+=13*np.sin(1.11*np.arange(32))
    ridge[:5,2]+=[9,16,5,20,6]
    ridge[5:,2]+=[19,0,-12,13,9,11,-8,8]
    ridge[2,:2]=[-23,-257]
    ridge[5,:2]=[323,-60]
    peak[[0,1,3,7],2]+=[14,11,7,9]
    # A heavier upper bed. Its front slope breaks abruptly, low layers remain visible.
    if s.relief:
        ridge[:6,:] = [
            [-295,-140,392],[-187,-224,406],[-33,-268,382],
            [141,-241,399],[265,-174,401],[346,-62,395]]
        ridge[6:,2]+=[6,0,3,-4,-1,22,6]
        peak[0]=[-179,-17,440]
        peak[1]=[-126,-129,427]
        peak[2]=[45,-119,416]
        peak[3]=[221,-25,419]
        peak[4]=[162,101,408]
        peak[7]=[-225,56,425]
        if s.hook:ridge[:6,2]-=[4,7,10,8,7,3]
    ring=rocks[:,:3]
    tx=rocks[:,3].astype(int)
    # Subdivide long chips without losing the major planar silhouette.
    rng=np.random.default_rng(445 if not s.hook else 993)
    def changes(n):
        return rng.uniform(-1,1,(n,3))
    n=len(ring)
    inner=ring*[.64,.641,0]+[0,0,232]
    low=ring*[.805,.802,0]+[0,0,242]
    low[:,2]+=(ring[:,2]-304)*.58
    shelf=ring*[.949,.935,1]-[0,0,56]
    shelf[:,2]+=rng.uniform(-7,6,n)
    shelf[:,2]=np.maximum(shelf[:,2],np.where(np.abs(ring[:,0])<170,254,241))
    edge=ring*[1.004,1.004,1]-[0,0,15]+changes(n)*[4,3,8]
    first=ring*[.973,.972,1]+[0,0,9]+changes(n)*[5,5,6]
    rows=[np.array([[0,0,223]]),inner,low,shelf,edge,ring,first]
    verts=np.concatenate(rows).tolist()
    faces=[]
    # Bottom polar projection, folded side unwrap and planar crown.
    for i in range(n):
        faces.append([0,1+(i+1)%n,1+i])
    for j in range(len(rows)-2):
        for i in range(n):
            a=1+j*n+i
            b=1+j*n+(i+1)%n
            faces.extend([[a,b,a+n],[b,b+n,a+n]])
    top=len(faces)
    def join(start,cnt,second,ref):
        for i in range(cnt):
            h=(i+1)%cnt
            a,b=start+i,start+h
            u,v=second+ref[i],second+ref[h]
            assert u==v or v==u+1 or v==second
            if u!=v:
                if norm(np.subtract(verts[a],verts[v]))<norm(np.subtract(verts[b],verts[u])):
                    faces.extend([[a,b,v],[a,v,u]])
                    continue
                faces.append([b,v,u])
            faces.append([a,b,u])
    b1=len(verts)
    verts.extend(ridge.tolist())
    join(b1-n,n,b1,tx)
    if s.relief:
        # A broken step in the cleavage. Peaks, troughs and hard sloping banks.
        broken=[]
        bridge=[]
        c0=V(-33,0,426)
        for ii,(r1,r2) in enumerate(zip(ridge,np.roll(ridge,-1,axis=0))):
            start=len(broken)
            inner=unit((c0-r1)*[1,1,0])
            lip=r1+inner*11+Z*([12,10,15,7,12,8,4,8,5,9,10,13,5][ii])
            broken.append(lip)
            for q in ([.21,.41,.62,.8] if ii in [0,1,2,3,7,11] else [.28,.57,.78]):
                r=r1+(r2-r1)*q
                extra=np.random.default_rng(692+ii*17+int(q*100))
                inward=unit((c0-r)*[1,1,0])
                offset=extra.uniform(9.6,13.) if ii!=1 else (16 if .4<q<.51 else 11.)
                height=extra.uniform(5,16)
                broken.append(r+inward*offset+Z*height)
            bridge.append((ii,start,len(broken)-start))
        first_lip=len(verts)
        verts.extend([row.tolist() for row in broken])
        for ii,start,count in bridge:
            a,b=b1+ii,b1+(ii+1)%len(ridge)
            x,y=first_lip+start,first_lip+((start+count)%len(broken))
            l=count//2
            # Split the long lower edge as well, so the steep bank is made from
            # short triangular facets instead of a thin fan along the ridge.
            mid=len(verts)
            verts.append(((np.array(verts[a])+verts[b])*.5).tolist())
            prev=next(j for j in range(top,len(faces)) if a in faces[j] and b in faces[j])
            corner=next(k for k in faces[prev] if k not in (a,b))
            faces[prev]=[corner,b,mid]
            faces.append([corner,mid,a])
            for j in range(count):
                left=x+j
                right=x+j+1 if j<count-1 else y
                anchor=a if j==0 else b if j==count-1 else mid
                faces.append([anchor,right,left])
            faces.append([a,mid,x+1])
            faces.append([mid,b,x+count-1])
        # Each ridge point is assigned to its own peak. Split the strip at its midpoint.
        ref=[0,1,2,2,3,3,4,4,5,6,6,7,0]
        id_map=[]
        for ii,start,count in bridge:
            for j in range(count):id_map.append(ref[ii if j<=count//2 else (ii+1)%len(ref)])
    b2=len(verts)
    verts.extend(peak.tolist())
    if s.relief:join(first_lip,len(broken),b2,id_map)
    else:join(b1,len(ridge),b2,[0,1,2,2,3,3,4,4,5,6,6,7,0])
    b3=len(verts)
    verts.append(cap.tolist())
    for i in range(len(peak)):
        faces.append([b2+i,b2+(i+1)%len(peak),b3])
    verts=np.asarray(verts)
    faces=np.asarray(faces)
    uv=np.zeros((len(faces),3,2))
    def planar(start,end):
        p=verts[faces[start:end],:2]
        r=dims(p.reshape(-1,2))
        return r,(p-p.min((0,1)))/r
    wh,uv[:n*3]=planar(0,n*3)
    r,uu=planar(top,None)
    assert np.min(np.linalg.det(uu[:,1:]-uu[:,:1]))>0,'folded cap'
    # row low to row first, split after the underside.
    d=np.cumsum(np.r_[0,norm(np.roll(ring,-1,axis=0)-ring)])
    v=np.cumsum(np.r_[0,[norm(x-y).mean() for x,y in zip(rows[2:-1],rows[3:])]])
    v=v/v[-1]
    wall=uv[n*3:top]
    for j,f in enumerate(faces[n*3:top]):
        col=(f-1)%n
        if n-1 in col:col=np.where(col==0,n,col)
        wall[j]=np.stack((d[col]/d[-1],v[(f-1)//n-1]),axis=1)
    s.add('Fault','body','slate',verts,faces,uv,wh*.42,.16,1.32,
          [(n*3,[d[-1]*.72,119],wall,'Bedding'),(top,r*1.44,uu,'Crown')])
    t=verts[faces[top:]]
    def zmap(xy):
        b=np.linalg.solve(t[:,1:,:2].swapaxes(-1,-2)-t[:,:1,:2].swapaxes(-1,-2),
                          (xy-t[:,0,:2])[...,None])[...,0]
        bary=np.column_stack([1-b.sum(1),b])
        h=np.where(bary.min(1)>-1.e-6)[0]
        assert len(h)
        return (bary[h[0]]*t[h[0],:,2]).sum()
    # Long pale mineral seam with a second smaller fragment.
    for j,(x,y,width,height,theta) in enumerate([(-119,-69,87,39,.74),(105,-117,48,25,.76)]):
        if s.hook:x,y=x+7,y-14
        loc=V(x,y)
        d=polar(19,.78,.28) * [width,height]
        d=d@np.array([[math.cos(theta),math.sin(theta)],[-math.sin(theta),math.cos(theta)]])
        d*=rng.uniform(.86,1.095,(len(d),1))
        def vein(point,h):return np.r_[point,zmap(point)+h]
        for k,material in enumerate(['matrix','calcite']):
            outline=[]
            for rad,h in ([(1.12,-17),(1.095,.7),(.927,2.2)] if k==0 else [(1.,-11),(.989,3.8),(.832,6.1),(.48,6.5)]):
                outline.append(np.array([vein(loc+di*rad,h+rng.uniform(-1.5,1.5)) for di in d]))
            s.loft(material+str(j),'body',material,vein(loc,-20),outline,vein(loc,5.7 if k==0 else 8.5),
                   weight=.84,smooth=.32)
