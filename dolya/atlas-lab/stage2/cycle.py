"""Bounded local counterfactuals, 12 periods of six game days. No background clock."""
from collections import Counter

from dataclasses import dataclass, field
from pathlib import Path

MODES={'quiet':'Без работ','regular':'По заказу','strip':'Сплошной сбор',
       'rivals':'Соперники','loss':'Гибель охотников','dry':'Нет притока'}
DAYS=(0,6,12,18,24,30,36,42,48,54,60,66,72)
def read_web(book):
    web={}
    for line in Path(__file__).with_name('web.psv').read_text(encoding='utf8').splitlines():
        p,*t=line.split('|')
        n,q,root,grazer,hunter,scav,rival,hazard,to,flux,shelter=p.split()
        assert n not in web and abs(int(n)-int(to))==1 and to in book['sites']
        for collection,keys in [('lots',[q,root]),('animals',[grazer,hunter,scav,rival]),('hazards',[hazard])]:
            for k in keys: assert book[collection][k]['floor']==n,(n,k)
        a=book['animals']
        assert len({grazer,hunter,scav,rival})==4
        assert root in a[grazer]['diet'] and grazer in a[hunter]['diet'] and 'dead' in a[scav]['diet']
        assert book['lots'][q]['renew_days'] and book['lots'][root]['renew_days']
        assert all(t) and len(t)==9
        web[n]=dict(quarry=q,root=root,grazer=grazer,hunter=hunter,scavenger=scav,competitor=rival,
                    hazard=hazard,to=to,flux=int(flux),shelter_cap=int(shelter),
                    **dict(zip('question judgement territory limit migration low_sign scar after_loss rival_sign'.split(),t)))
    assert web.keys()==book['sites'].keys()
    return web

@dataclass
class Stock:
    cap:int
    delay:int
    taken:Counter=field(default_factory=Counter)
    due:list=field(default_factory=list)
    grown:int=0
    quality:list=field(default_factory=list)
    def __post_init__(self):
        if self.delay<=0: raise ValueError('calendar supply forbidden')
        self.quality=['обычная']*self.cap
    def __len__(self): return len(self.quality)
    def check(self):
        assert len(self)+len(self.due)==self.cap
        assert self.cap+self.grown==len(self)+sum(self.taken.values())
    def pull(self,count,owner,day):
        if count<0: raise ValueError(count)
        n=min(len(self),count)
        self.taken[owner]+=n
        self.due.extend([day+self.delay]*n)
        removed=self.quality[:n]
        del self.quality[:n]
        self.check()
        return removed
    def grow(self,day):
        if not self.due or self.due[0]>day: return False
        self.due.pop(0)
        self.grown+=1
        self.quality.append('слабая')
        self.check()
        return True

@dataclass
class Remains:
    animal:str
    expired_day:int
    consumed:bool=False
    def claim(self,source,day):
        if self.consumed or day>=self.expired_day or self.animal!=source: return False
        self.consumed=True
        return True

class Region:
    def __init__(self,n,book):
        self.n=n
        self.web=book['web'][n]
        self.q,self.r=(Stock(cap,book['lots'][self.web[key]]['renew_days'])
                       for cap,key in ((5,'quarry'),(6,'root')))
        self.prey=8
        self.away=0
        self.hunt=2
        self.scav=2
        self.history=[]
        self.totals=Counter()
        self.since=0
        self.affected=False
        self.lost=False
        self.dead=[]
        self.rival_seen=False
    def gather(self,owner,t,rock,bed):
        q=len(self.q.pull(rock,owner,t))
        r=len(self.r.pull(bed,owner,t))
        self.totals['unfilled']+=rock+bed-q-r
        self.rival_seen=owner=='other' and q+r>0 or self.rival_seen
        if q+r: self.since=0
        if not self.q: self.affected=True
    def start(self,t,mode):
        self.rival_seen=False
        if mode=='loss' and t==0:
            self.dead.extend(Remains(self.web['hunter'],t+7) for _ in range(self.hunt))
            self.totals['hunter_death']+=self.hunt
            self.hunt=0
            self.lost=True
        if mode=='rivals' and t==6:
            # One field party, first at the same address.
            self.gather('other',t,5,4)
        if mode in ('regular','rivals','loss') and t%12==0 and t<60:
            self.gather('crew',t,1,0)
        if mode in ('strip','dry') and t<36:
            self.gather('crew',t,5,5)
    def regenerate(self,t,mode):
        self.since+=6
        supply=0 if mode=='dry' else self.web['flux']
        self.totals['inflow']+=supply
        # A patch can draw one recovery unit; never refill from a calendar alone.
        for patch in (self.r,self.q,self.r,self.q):
            if supply and patch.grow(t):
                supply-=1
        self.totals['unused']+=supply
        if len(self.q)>=3 and len(self.r)>=4 and self.since>=12:
            self.affected=False
        if self.since>=36 and len(self.q):
            self.q.quality[0]='выдержанная'
    def herbivores(self,t,guest,refuge):
        # Food is the disposable canopy, not the living root lots.
        food=2*len(self.r)
        shared=min(guest,food)
        food-=shared
        self.totals['shared']+=shared
        self.feed=food
        missing=max(0,self.away-refuge)
        if missing:
            self.away-=missing
            self.prey+=missing
            self.totals['evicted']+=missing
        if self.away and self.prey<food and self.prey<10:
            ret=min(2,self.away,food-self.prey,10-self.prey)
            self.away-=ret
            self.prey+=ret
            self.totals['came_back']+=ret
        surplus=max(0,self.prey-food)
        flee=min(surplus,refuge-self.away)
        self.away+=flee
        self.totals['moved']+=flee
        self.prey-=surplus
        self.totals['starved']+=surplus-flee
        self.dead.extend(Remains(self.web['grazer'],t+7) for _ in range(surplus-flee))
        # Birth after a full period with enough canopy. Adults must still exist.
        if self.prey>=2 and self.prey<min(10,food) and len(self.r)>=4:
            self.prey+=1
            self.totals['born']+=1
        assert self.prey<=food
        if self.hunt and self.prey>=4:
            self.prey-=1
            self.totals['killed']+=1
            # One meal leaves a remnant that cannot also yield an intact part.
            self.dead.append(Remains('scraps',t+7))
        elif self.hunt and self.prey<4:
            self.hunt-=1
            self.totals['hunter_out']+=1
        elif not self.hunt and not self.lost and self.prey>=7 and self.totals['hunter_out']:
            self.totals['hunter_out']-=1
            self.hunt+=1
        if self.hunt==1 and self.prey>=8 and self.totals['hunter_out']:
            self.totals['hunter_out']-=1
            self.hunt+=1
    def clean(self,t):
        self.totals['decayed']+=sum(d.expired_day<=t for d in self.dead)
        self.dead=[d for d in self.dead if d.expired_day>t]
        # At most one extra local unit at a kill; otherwise scavengers disperse.
        if len(self.dead)>=2 and self.scav<3 and self.scav:
            self.scav+=1
        meals=min(self.scav,len(self.dead))
        for d in self.dead[:meals]: assert d.claim(d.animal,t)
        self.dead=self.dead[meals:]
        self.totals['meals']+=meals
        if meals<self.scav and self.scav>1: self.scav-=1
        # One detritivore can remain on the inflowing litter alone.
        if self.scav==1 and not meals and self.feed==0: self.scav=0
    def save(self,t):
        c=self.totals
        self.q.check()
        self.r.check()
        assert 8+c['born']==self.prey+self.away+c['killed']+c['starved']
        assert 2==self.hunt+c['hunter_death']+c['hunter_out']
        assert c['inflow']==self.r.grown+self.q.grown+c['unused']
        assert c['hunter_death']+c['starved']+c['killed']==c['meals']+c['decayed']+len(self.dead)
        assert 0<=self.away<=self.web['shelter_cap']
        assert 0<=self.prey<=10 and 0<=self.scav<=3 and 0<=self.hunt<=2
        self.history.append(dict(day=t,quarry=len(self.q),root=len(self.r),prey=self.prey,hunter=self.hunt,
            scavenger=self.scav,shelter=self.away,affected=self.affected,observed_rival=self.rival_seen,
            quality=self.q.quality[0] if self.q else None,crew=self.q.taken['crew'],other=self.q.taken['other'],
            low=len(self.r)<=2,unfilled=c['unfilled'],recovered=self.q.grown,root_recovered=self.r.grown,
            crew_root=self.r.taken['crew'],other_root=self.r.taken['other'],shared=c['shared']))
    def result(self):
        return dict(series=self.history,totals=dict(self.totals))

def run(book,mode,only=None):
    if mode not in MODES: raise ValueError(mode)
    regions={n:Region(n,book) for n in book['sites']}
    for t in DAYS:
        visitors=Counter()
        paths={}
        free={n:2*len(r.r) for n,r in regions.items()}
        for n,r in regions.items():
            dst=r.web['to']
            # Frontier holds a finite separate refuge on litter even if crops have gone.
            paths[n]=min(r.web['shelter_cap'],2+free[dst])
            hosted=min(free[dst],r.away)
            visitors[dst]+=hosted
            free[dst]-=hosted
        for n,r in regions.items():
            policy=mode if only is None or only==n else 'quiet'
            if t: r.regenerate(t,policy)
            r.start(t,policy)
            if t:
                r.herbivores(t,visitors[n],paths[n])
                r.clean(t)
            r.save(t)
    return {n:r.result() for n,r in regions.items()}

def experiments(book):
    return {mode:run(book,mode) for mode in MODES}
