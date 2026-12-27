"""Fixed orthographic 1920x1080 QA. Lossless central crops keep the original pixel scale."""
from exhibit import *
from PIL import Image
import itertools

def frames():
    close=[]
    field=[]
    detail=[]
    for key in ('K01','F03'):
        poses=[('Ambush',0.),('Ambush',.9),('Ambush',1.4)] if key=='K01' else [('Snatch',0.),('Snatch',.7),('Snatch',35/30.)]
        for (i,(act,t)),az,kind,rev in itertools.product(enumerate(poses),[0,90,180,270],['day','fire','mask'],'OG'):
            tag=key+rev
            suffix=tag+'-%d-%03d-'%(i,az)+kind
            mat='mask' if kind=='mask' else 'pbr'
            for span,el,bank in [(2.67,30.,False),(16.,49.,True),(32.,54.,True)]:
                w,h=(1320,1060) if span<3 else (300,236) if span==16 else (150,118)
                row=pose_job(tag,suffix+'-%02d'%span,act,t=t,az=az,el=el,span=span,
                         at=[0,.415,.253],warm=kind=='fire',mat=mat,bank=bank,crop=[w,h])
                (close if span<3 else field).append(row)
        for az,rev in itertools.product(range(0,360,45),'OG'):
            detail.append(pose_job(key+rev,key+rev+'-turn-%03d'%az,az=az,el=18.,span=2.65,crop=[1300,1060],mat='clay'))
        for rev in 'OG':
            for v,el in [('above',89.99),('below',-78.)]:
                detail.append(pose_job(key+rev,key+rev+'-'+v,az=0.,el=el,span=2.65,crop=[1300,1060],mat='clay'))
        for rev in 'OBEG':
            for view,az,el,span,at in [
                ('head',-11.,12.,.54,[0,.36,.481]),
                ('palm',-27.,20.,.585,[-.62,.218,.861]) if key=='K01' else ('palm',-44.,10.,.528,[-.735,1.005,.63]),
                ('three',-23.,27.,2.15,[0,.421,.24])]:
                detail.append(pose_job(key+rev,key+rev+'-'+view,az=az,el=el,span=span,at=at,crop=[1620,1080]))
        for chan in ['color','normals','noNormals','noOrm','mask','clay','pbr']:
            for rev in 'OG':
                detail.append(pose_job(key+rev,key+rev+'-'+chan,az=22,el=42,span=2.28,mat=chan,crop=[1500,1080]))
        for idx,t in enumerate([0.,.9,1.4]):
            for angle,span in itertools.product([0.,90.,180.,270.],[2.65,16.,32.]):
                if key=='K01':
                    detail.append(pose_job('K01G','chip-%d-%03d-%02d'%(idx,angle,span),'Ambush',t=t,az=angle,
                                span=span,el=54. if span==32. else 49.,mat='chip',crop=[1350,1080] if span<3 else [280,238]))
        detail.append(pose_job(key+'G',key+'G-replay',az=22,el=42,span=2.28,mat='pbr',crop=[1500,1080]))
    return dict(field=field,close=close,detail=detail)

def analyse(out):
    data={}
    for folder,rows in frames().items():
        base=out/folder
        assert read(base/'shots.json')==rows
        assert {f.stem for f in base.glob('*.png')}=={r['file'] for r in rows}
        images={}
        chips={}
        for d in rows:
            name=d['file']
            im=np.array(Image.open(base/(name+'.png')))[:,:,:3]
            assert list(im.shape[1::-1])==d['crop']
            if d.get('mat')=='chip':
                chips[name]=dict(maximum=int(im.max()),visible=int((im[:,:,0]>=128).sum()),area=float(im[:,:,0].sum()/255))
                continue
            assert np.ptp(im)>20,name
            if d.get('mat')=='mask':
                y,x=np.nonzero(im[:,:,0]>128)
                assert len(y)>0
                images[name]=[int(x.min()),int(y.min()),int(im.shape[1]-1-x.max()),int(im.shape[0]-1-y.max()),len(y)]
        data[folder]=dict(shots=len(rows),masks=images,chips=chips)
        print(folder,len(rows),'min border',min(min(r[:4]) for r in images.values()),flush=True)
        if folder=='detail':
            def values(name):return np.array(Image.open(base/(name+'.png'))).astype(float)[:,:,:3]
            effects={}
            for key in ['K01G','F03G']:
                mask=values(key+'-mask')[:,:,0]>127
                control=values(key+'-pbr')
                effects[key]={}
                for chan in ['replay','noNormals','noOrm','color','clay','normals']:
                    delta=abs(control-values(key+'-'+chan))[mask]
                    effects[key][chan]=dict(mean=float(delta.mean()),p95=float(np.percentile(delta,95)),maximum=float(delta.max()))
            data[folder]['effects']=effects
            print('changes',[(key,[(k,round(v['mean'],3)) for k,v in raw.items()]) for key,raw in effects.items()])
            print('chip',[(k,v['visible']) for k,v in chips.items() if k.endswith('-02')])
    write(out/'matrix.json',data)

if __name__=='__main__':
    work,dst,out=map(Path,sys.argv[1:4])
    if len(sys.argv)>4:
        tasks=frames()
        for folder in sys.argv[4:]:take(work,dst,tasks[folder],out/folder,1920,1080)
    else:analyse(out)
