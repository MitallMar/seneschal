"""Matched Godot captures. Light, attachment, concealed surfaces, field of view."""
from forge import work,finish
from roots import *
from stage import run
from PIL import Image
import numpy as np

def shots():
    rows=[]
    for b in (0,1):
        for mode in (0,1,2):
            def shot(slug,**kw):
                rows.append(dict(id=f'{b}_{mode}_'+slug,body=b,mode=mode,**kw))
            size=[2.42,2.1][b]
            for t,tag in [(0,'idle'),(2.4,'cover')]:
                for label,view,az,el in [('face',0,0,0),('side',2,90,4),('rear',3,179,8),
                                         ('turn',0,38,10),('elbow',1,119,15),('high',7,32,62)]:
                    shot(tag+'_'+label,view=view,az=az,el=el,size=size,time=t)
                shot(tag+'_arm',view=4,az=254,el=17,size=.95 if not b else .82,time=t)
                shot(tag+'_palm',view=9,az=268,el=15,size=.46 if not b else .37,time=t)
                shot(tag+'_open',view=4,az=280,el=22,size=.94 if not b else .8,time=t,parts=True)
                shot(tag+'_bare',view=4,az=254,el=17,size=.95 if not b else .82,time=t,hide=True)
                shot(tag+'_game',view=8,size=17.5 if not b else 14.4,time=t,lod=True)
                shot(tag+'_sil',view=8,size=17.5 if not b else 14.4,time=t,lod=True,mask=True)
            shot('front',view=5,az=0,el=0)
            shot('inside',view=6,az=180,el=0)
            shot('profile',view=6,az=99,el=7)
            shot('lining',view=6,az=151,el=20)
            shot('clay',view=6,az=132,el=18,plain=True)
            shot('under',view=4,az=210,el=-50,size=.89)
            for grade in (0,1,2):
                shot('light'+str(grade),grade=grade,az=25,el=3,size=size)
                shot('cloth'+str(grade),grade=grade,az=127,el=8,size=size)
            if mode==0 and b==0:shot('repeat',grade=0,az=25,el=3,size=size)
    return rows

def metrics(folder,actual):
    def im(k):
        return np.asarray(Image.open(folder/(k+'.png')).convert('RGB')).astype(float)
    measures={}
    for b in (0,1):
        for mode in (0,1,2):
            stem=f'{b}_{mode}_'
            for tag in ['light','cloth']:
                keys=[stem+tag+str(i) for i in range(3)]
                for k in ['camera','height','board','bones','layers','source','resolution']:
                    require(actual[keys[0]][k]==actual[keys[1]][k]==actual[keys[2]][k],'different '+k)
                a,x,y=map(im,keys)
                mask=np.ptp(a,axis=2)>28
                require(mask.sum()>10000,'no colour')
                def color(p):
                    v=p[mask]
                    l=v@[.2126,.7152,.0722]
                    return [round(float(z),2) for z in (l.mean(),np.percentile(l,95),np.ptp(v,axis=1).mean())]
                series=[color(o) for o in (a,x,y)]
                require(series[0][0]>series[1][0]+2 and abs(series[1][0]-series[2][0])<.25 and
                        series[1][2]>series[2][2]+4,'ineffective light test')
                measures[stem+tag]=series
            for tag in ['idle','cover']:
                mask=im(stem+tag+'_sil')[:,:,0]>128
                y,x=np.nonzero(mask)
                measures[stem+tag]=dict(width=int(np.ptp(x)+1),height=int(np.ptp(y)+1))
                require(93<=np.ptp(y)+1<=107,'wrong field distance')
    noise=abs(im('0_0_light0')-im('0_0_repeat'))
    measures['repeat_mae']=round(float(noise.mean()),5)
    require(noise.mean()<.15,'unstable control')
    for k,r in actual.items():
        require(r['resolution']==[1600,1000],'wrong capture resolution')
        if '_inside' in k or '_profile' in k or '_front' in k or '_lining' in k or '_clay' in k:
            require(not r['layers'],'detached')
        elif any(k.endswith('_'+s) for s in ('arm','palm','open','bare','under')):
            require(set(r['layers'])=={'E18.L','E39.L','E37.L','EQ13.L'},'arm isolation')
        else:
            require(len(r['layers'])==24 and all(s in r['layers'] for s in ['E21','E31','E18.L','EQ13.L']) and
                    not any(s.startswith(('EQ18','E11')) for s in r['layers']),'outfit changed')
    return measures

def plates(store,stages):
    room=stages['stand']
    def build(d):
        stats=run(room.path/'room',d,shots(),'1600x1000')
        results=metrics(d,stats)
        save(d/'light.json',results)
        return dict(frames=len(stats),light=results['0_0_light'],size=results['0_2_idle'])
    stages['plates']=store.run('plates','03',room.hashes,[D/'plates.py',D/'stage.py'],build,[ENGINE])
if __name__=='__main__':
    store=Store(WORK/'store')
    stages=work(store,'stand')
    plates(store,stages)
    finish(store,stages)
    print(stages['plates'].result)
