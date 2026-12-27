"""Identify the concealed working facet by 3D visibility, independently of texture filters."""
from transfer import *
from scipy import ndimage as nd

def measure_visible(work,root):
    with np.load(root/'cage.npz') as data:m=dict(data)
    names,_,_,anim=arrays(work/'reference','K01')
    jaw=[names.index('palm.R'),names.index('finger.R')]
    aa=anim['K01_Ambush']
    signs=[]
    visible=[]
    for k in [0,108]:
        verts=mv(aa['D'][k,m['owner']],m['v'])+aa['P'][k,m['owner']]
        center=verts[np.isin(m['owner'],jaw)].mean(0)
        data=[]
        for az in range(0,360,15):
            for el in [44,49,54,62]:
                a,t=map(math.radians,(az,el))
                c=V(math.sin(a)*math.cos(t),-math.cos(a)*math.cos(t),math.sin(t))
                right=unit(np.cross(Z,c))
                mat=np.array([right*3.1,np.cross(right,c)*3.1,c])
                p=(verts-center)@mat.T+[768,768,0]
                z=scan(work,p[m['f']],1536,True)
                data.append(np.bincount(z[...,0].view('i').ravel()+1,minlength=len(m['f'])+1)[1:])
        visible.append(np.stack(data))
    closed,wind=visible
    allow=(closed.max(0)==0)&(wind.max(0)>6)&np.isin(m['owner'][m['f'][:,0]],jaw)
    np.savez(root/'sight.npz',closed=closed,wind=wind,allow=allow)
    for p in read(root/'parts.json')['parts']:
        a,b=p['start'],p['faces']
        sel=np.flatnonzero(allow[a:a+b])+a
        if not len(sel):continue
        uv=m['uv'][sel].reshape(-1,2)*2048
        print(p['name'],len(sel),'size',dims(uv).round(),'max visible',wind[:,sel].sum(1).max(),'coverage',wind[1::24,sel].sum(1))
if __name__=='__main__' and '--finish' not in sys.argv:measure_visible(Path(sys.argv[1]),Path(sys.argv[2]))

def islands(base):
    from scipy.sparse.csgraph import connected_components
    root=base/'K01'
    with np.load(root/'cage.npz') as data:m=dict(data)
    uv=m['uv']*[2048.,-2048.]+[0.,2048.]
    report=read(root/'parts.json')
    with np.load(root/'sight.npz') as data:
        allow=data['allow']
        wind=data['wind']
    keep=[]
    for part in report['parts']:
        a,b=part['start'],part['faces']
        q=np.flatnonzero(allow[a:a+b])+a
        if not len(q):continue
        qt=uv[q]
        n,lab=connected_components(((qt[:,None,:,None,:]==qt[None,:,None,:,:]).all(-1)).sum((2,3))>=2)
        for i in range(n):
            sel=q[lab==i]
            effect=wind[:,sel].sum(1).max()
            if effect<1000:continue
            frm=np.floor(uv[sel].min((0,1))).astype(int)
            to=np.ceil(uv[sel].max((0,1))).astype(int)
            keep.append((effect,part['name'],sel,frm,to))
    old=np.load(root/'transfer2048.npz')['low'][:,:,0].view('i')
    free=(old<0).astype('u1')
    moves=[]
    for effect,name,sel,frm,to in sorted(keep,key=lambda x:-x[0]):
        w,h=to-frm+2
        dist=cv.distanceTransform(free,cv.DIST_C,3)
        score=cv.erode(dist,np.ones((h,w),'u1'))
        border=9
        valid=score[h//2+border:2048-(h+1)//2-border,w//2+border:2048-(w+1)//2-border]
        y,x=np.unravel_index(valid.argmax(),valid.shape)
        margin=int(valid.max())
        if margin<22:continue
        corner=np.array([x,y])+border+1
        tx,ty=corner
        free[ty:ty+h,tx:tx+w]=0
        delta=corner-frm
        moves.append(dict(name=name,ids=sel.tolist(),margin=margin,dx=int(delta[0]),dy=int(delta[1]),effect=int(effect)))
        print(name,len(sel),margin,tuple(map(int,corner)),effect,flush=True)
    return moves

def relocate(src,dst,work,moves):
    dst.mkdir(parents=True,exist_ok=False)
    for name in ['parts','master']:
        meta=read(src/(name+'.json'))
        meta['supplement']=moves
        stage='master' if name=='master' else 'cage'
        with np.load(src/(stage+'.npz')) as file:m=dict(file)
        for item in moves:
            delta=np.array([item['dx'],-item['dy']])/2048.
            ids=np.array(item['ids'])
            if stage=='master':
                original=read(src/'parts.json')['parts']
                part=next(j for j,p in enumerate(original) if p['name']==item['name'])
                a,b=original[part],meta['parts'][part]
                ids=(b['start']+(ids-a['start'])[None]+a['faces']*np.arange(4**b['level'])[:,None]).ravel()
            m['uv'][ids]+=delta
        assert m['uv'].min()>=0 and m['uv'].max()<=1.
        np.savez(dst/(stage+'.npz'),**m)
        write(dst/(name+'.json'),meta)
        del m
    import shutil
    shutil.copyfile(src/'basis.npz',dst/'basis.npz')
    # A pure chart translation leaves the tangent axes and their signs intact.
    from paint import png,dilate
    a=np.load(dst/'cage.npz')['uv']
    b=np.load(dst/'master.npz')['uv']
    for n in (2048,4096):
        low=atlas(work,a,n)[:,:,0].view('i').copy()
        hi=atlas(work,b,n)[:,:,0].view('i').copy()
        assert np.array_equal(low>=0,hi>=0)
        print(n,int((low>=0).sum()),'covered and matched',flush=True)
    valid=low>=0
    ext=dilate(valid)
    out=dst/'final/G'
    out.mkdir(parents=True)
    chips=np.zeros((4096,4096),'u1')
    for kind in ['albedo','normal','orm','micro']:
        orig=cv.imread(str(src/'no_chip/G'/(kind+'.png')))
        image=orig.copy()
        for item in moves:
            y,x=np.where(np.isin(low,item['ids']))
            pixels=orig[y-item['dy']*2,x-item['dx']*2]
            if kind=='albedo':
                lum=pixels[:,::-1]@[.25,.68,.07]
                q=np.clip(.52+(lum-105.)*.006,.12,.98)
                pixels=np.clip(shade(V(18,96,191),V(117,229,255),q),0,255)
                chips[y,x]=255
            image[y,x]=pixels
        im=image.reshape(-1,3)[ext][:,:,::-1].astype('f')
        if kind=='albedo':
            neutral_src=orig.copy()
            for item in moves:
                y,x=np.where(np.isin(low,item['ids']))
                neutral_src[y,x]=orig[y-item['dy']*2,x-item['dx']*2]
            plain=neutral_src.reshape(-1,3)[ext][:,:,::-1].astype('f')
            fringe=ramp(12.,3.,cv.distanceTransform((chips==0).astype('u1'),cv.DIST_L2,5))
            im=shade(plain,im,fringe)
        png(out/(kind+'.png'),im)
        if kind!='micro':
            (out/'2k').mkdir(exist_ok=True)
            small=cv.resize(im,(2048,2048),interpolation=cv.INTER_AREA)
            if kind=='normal':small=(unit(small-127.5)+1.)*127.5
            png(out/'2k'/(kind+'.png'),small)
            if kind=='albedo':
                (dst/'no_chip/G/2k').mkdir(parents=True)
                png(dst/'no_chip/G/2k/albedo.png',cv.resize(plain,(2048,2048),interpolation=cv.INTER_AREA))
            else:shutil.copyfile(out/'2k'/(kind+'.png'),dst/'no_chip/G/2k'/(kind+'.png'))
    png(out/'coverage.png',valid*255.)
    png(out/'chip.png',chips.ravel()[ext].astype('f')*fringe)
    write(dst/'translation.json',moves)

def experiment(work,base,test,compare_folder):
    from pack import pack
    from reveal import images,compare
    import shutil
    from PIL import Image
    d=test/'K01'
    relocate(base/'K01',d,work,islands(base))
    pack(work,d,d/'final/G/2k',test/'K01G.glb')
    shutil.copytree(d/'final/G/2k',test/'2k')
    Image.open(d/'final/G/chip.png').resize((2048,2048),Image.Resampling.BOX).save(test/'chip.png')
    images(work,test,test,compare_folder)
    compare(compare_folder)

if __name__=='__main__' and '--finish' in sys.argv:
    work=Path(sys.argv[1])
    experiment(work,Path(sys.argv[2]).parent,work/'hidden2',work/'ablate3')
