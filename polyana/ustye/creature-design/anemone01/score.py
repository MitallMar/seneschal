"""One 18 s rest phrase and a 5 s orientation phrase. Angles in degrees, times in seconds."""
from math import sin,cos,pi
RATE=60
LENGTHS={'Anemone':1080,'Attend':300}
LIMIT=.34
KEYS=['Lip%d'%(j+1) for j in range(5)]
def ease(x):
    x=min(1.,max(0.,x))
    return min(1.,x*x*x*(10+x*(6*x-15)))
def bell(t,a,b,c,d):
    return ease((t-a)/(b-a))*(1.-ease((t-c)/(d-c)))
def cubic(t,knots):
    # A C1 Hermite curve. Flat at extrema, explicit holds, no ringing.
    if t<=knots[0][0]:return knots[0][1]
    if t>=knots[-1][0]:return knots[-1][1]
    def slope(i):
        if i==0 or i==len(knots)-1:return 0.
        x,a=knots[i-1];y,b=knots[i];z,c=knots[i+1]
        l,r=(b-a)/(y-x),(c-b)/(z-y)
        if l*r<=0:return 0.
        return 2*l*r/(l+r)
    for i,((x,a),(y,b)) in enumerate(zip(knots,knots[1:])):
        if t<=y:
            f=(t-x)/(y-x)
            return a+(b-a)*f*f*(3-2*f)+(y-x)*f*(1-f)*((1-f)*slope(i)-f*slope(i+1))
def pulses(t,events):
    return sum(size*bell(t,*window)for size,*window in events)
# The stalk first drifts one way, follows a local disturbance, briefly stills,
# recoils with an uneven exhale and resumes a slower current. The base is fixed.
REST=[
 [(0,0),(1.54,4.6),(3.10,1.3),(4.85,-6.8),(5.76,-5.7),(6.58,-10.9),(7.22,-10.9),
 (8.08,-7.2),(9.63,2.4),(10.90,6.6),(11.95,4.9),(12.71,8.35),(13.28,8.35),(14.43,3.8),(15.69,-3.45),(16.65,-2.5),(17.38,0)],
 [(0,0),(1.02,2.3),(2.28,1.55),(3.39,-3.5),(4.40,-1.62),(5.62,1.9),(6.52,6.8),(7.25,6.8),
 (7.94,1.9),(8.86,-4.0),(10.05,-1.2),(11.66,3.6),(12.55,2.15),(13.35,2.15),(14.96,-2.8),(16.0,1.8),(17.34,0)],
 [(0,0),(1.85,2.8),(3.17,.7),(5.10,-3.6),(6.39,-1.25),(7.20,-1.25),(8.18,-2.65),
  (9.88,2.4),(11.14,3.45),(12.32,1.35),(13.22,1.35),(14.64,.24),(15.91,-2.69),(17.35,0)],
 [(0,0),(1.38,-1.42),(3.60,1.73),(5.15,.88),(6.51,-1.8),(7.25,-1.8),(8.98,2.1),(10.88,-1.39),
  (12.50,-.34),(13.26,-.34),(14.79,1.51),(16.09,-.86),(17.29,0)]]
WATCH=[
 [(0,0),(.29,-5.6),(.98,-24.4),(1.36,-24.4),(1.70,-20.),(2.66,30.),(2.92,28.5),(3.40,28.5),(4.24,2.9),(4.47,-1.15),(4.68,0)],
 [(0,0),(.66,9.3),(.97,7.3),(1.46,7.3),(1.92,4.2),(2.48,14.4),(2.90,10.9),(3.41,10.9),(3.95,3.8),(4.31,-1.2),(4.67,0)],
 [(0,0),(.98,-2.8),(1.42,-2.8),(2.47,3.96),(2.99,1.5),(3.53,1.5),(4.30,-1.12),(4.66,0)],
 [(0,0),(.64,-1.5),(1.29,-.6),(2.11,1.48),(2.86,-1.62),(3.35,-1.62),(4.25,.84),(4.67,0)]]
BREATH=[
 (.196,.08,1.47,1.57,2.93),(.121,2.62,3.40,3.46,4.66),(.225,4.40,6.28,7.15,8.34),
 (.091,8.32,8.90,9.04,9.81),(.174,9.58,11.38,11.58,12.42),
 (.129,12.28,12.99,13.50,14.62),(.21,14.59,16.05,16.18,17.57)]
GLANCE=[(.19,.0,.87,1.41,1.99),(.236,1.94,2.65,3.46,4.11),(.065,4.07,4.26,4.35,4.72)]
# Lobes in order: top, left, lower left, lower right, right.
# Time of initiation, amplitude, lead lobe, signed propagation delay, total envelope.
RIPPLES=[
 (.35,.088,3,.134,1.46),(2.64,.193,1,-.103,.84),(3.68,.083,2,.119,1.21),
 (5.45,.177,1,.115,1.32),(6.28,.116,0,-.061,.67),
 (7.63,.151,4,.094,.87),(8.63,.074,2,-.08,.49),
 (9.89,.121,3,-.148,1.52),(11.71,.205,4,-.085,.93),
 (12.87,.161,0,.066,.70),(14.14,.093,1,.18,1.32),
 (15.82,.169,2,.11,1.02),(16.88,.085,3,-.062,.69)]
PEEK=[(.31,.17,1,.083,.92),(1.06,.104,0,-.043,.70),(1.75,.113,2,.073,.64),
      (2.31,.207,4,-.094,1.02),(3.36,.138,3,.077,.63),(3.97,.086,1,-.05,.65)]
def opening(t,watch):
    local=[0.]*5
    for start,amplitude,lead,stagger,span in PEEK if watch else RIPPLES:
        for i,k in enumerate([1.,.72,.38,.28,.46]):
            j=(lead+i*(1 if stagger>0 else -1))%5
            z=(t-start-abs(stagger)*i)/(span*(1-.055*i))
            local[j]+=amplitude*k*bell(z,.0,.32,.412,1.)
    return local
def score(name,tick):
    t=tick/RATE
    scan=name=='Attend'
    sequence=WATCH if scan else REST
    lag=.295 if scan else .54
    def q(k,stage):return cubic(t-stage*lag,sequence[k])
    events=GLANCE if scan else BREATH
    left=sum(size*bell(t,*times)*(1.+.097*sin(1.+i*2.7))for i,(size,*times) in enumerate(events))
    right=sum(size*bell(t-(.104 if scan else .175)*cos(i*2.4),*times)*(.938+.14*sin(2.96*i-.79)) for i,(size,*times) in enumerate(events))
    boundary=ease(t/.31)*ease((LENGTHS[name]/RATE-t)/.41)
    left*=boundary;right*=boundary
    breath=.5*(left+right)
    lips=opening(t,scan)
    pulse=pulses(t,[(1,.51,1.04,1.25,1.8),(1,2.36,2.96,3.26,3.99)] if scan else
                 [(1,5.51,6.51,7.11,8.21),(.71,11.55,12.5,13.12,14.15)])
    # Breath, alert stillness and delayed soft-tissue response are separate clocks.
    wave=[]
    for i,at in enumerate([0.,.24,.47,.74,1.]):
        yaw=q(0,at)
        up=q(1,at)
        sway=q(2,at)
        if not i:
            wave.append((q(3,0)-breath*2.88,sway*.76,0.))
        else:
            amount=[0.,.20,.32,.30,.18][i]
            wave.append((-amount*(up+breath*5.7),[0.,.32,.19,.09,.0][i]*sway,
                         [0.,.43,.30,.17,.10][i]*yaw))
    bend=q(2,.8)*.70+q(0,.94)*.09
    control=.045+breath*.227+.031*pulse
    return dict(wave=wave,twist=bend,lips=lips,petals=control,
                scale=1.+.136*breath-.009*pulse,L=left,R=right)
