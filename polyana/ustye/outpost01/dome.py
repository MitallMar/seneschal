"""High vault behind the player silhouettes. Keep upper survey view possible."""
from drip import *
def dome():
    rand.seed(8711)
    layer('23 Deep vault')
    def vault(i,j):
        x=i*.51-18.36
        y=j*.64-7.34
        z=21.84-3.98*(x/16)**2+1.12*sin(.56*y-.34*x)+.67*cos(.84*x+.53*y)+u(-.46,.31)
        return x+u(-.14,.11),y+u(-.09,.12),z
    grid('cliff',72,79,vault,reverse=True,t=.48)
    # Tendon-like clusters follow actual bedding joints.
    for i in range(63):
        x=u(-14.35,14.4);y=u(-2,39)
        z=21.84-3.98*(x/16)**2+1.12*sin(.56*y-.34*x)+.67*cos(.84*x+.53*y)
        w=u(1.71,5.13)
        stone('cliff',x,y,z-.43,w*1.38,w*.831,u(2.4,4.6),228,u(.21,.6),u(-19,15),u(-28,17),t=u(.33,.51))
        if i%4==0:
            for j in range(11):
                xx=x+u(-.7,.76);yy=y+u(-.56,.63)
                horn(pick(['stone','calcite']),(xx,yy,z+1.12),-u(3.21,6.21),u(.097,.36),7,8,t=u(.24,.45))
    # End rock high enough to close off the void on the reverse angle.
    layer('24 Approach rock')
    grid('cliff',64,47,lambda i,j:(-18+i*.56,-7.2+.63*cos(i*.38)+.58*sin(j*.36)+u(-.21,.19),-4+j*.61),reverse=True,t=.46)
    for i in range(19):
        x=-17+i*1.89
        stone('cliff',x,-6.7+u(-.22,.21),5.18,u(2.9,6.61),u(2.42,5.36),u(10.61,18.42),432,.16,t=.64)
    # Close off ends of laterally visible sediment shelves.
    grid('stone',80,8,lambda i,j:(-20+i*.5,-4.76,-4.7+.44*j),t=.41)
def bank():
    """Slope between bedrock and tower, kept clear of the stair going."""
    rand.seed(7443)
    layer('25 Slip')
    for j in range(17):
        y=16.78+.38*j
        x=11.46+.33*sin(.74*j)+.36*(y>20)
        z=1.99+.08*sin(.81*j)+max(0,y-19.67)*.54
        d=u(.69,1.51)
        stone('stone',x+.19,y,z+.23,d,d*1.23,d*1.41,218,.31,u(-24,17),u(8,21))
        for i in range(9):
            zz=z+u(.01,.95);w=u(.17,.61)
            shard(pick(['grit','stone','stone','wet']),x+.22+u(-.33,.68),y+u(-.24,.23),zz,w*1.6,w,w*.64,u(-.43,.67),12,-17)
    for i in range(27):
        y=u(15,21.6);x=u(11.92,12.76)
        z=2.84+u(-.14,.92)
        stone('stone',x,y,z,u(1,2.1),u(1.5,2.41),u(1.31,2.31),284,.18,0,-12)
    # Buried buttress exposed by the failure of the lower stair side.
    for j in range(4):
        for i in range(4):
            brick('ash',3.014,15.28+j*2.35,-2.76+i*.48,.86-.094*i,.81,.468,.04,1.17)
    for i in range(7):
        brick('trim',3.002,18.42+i*.786,-1.03,.86,.784,.231,.028,1.26)
    # Lowered portions of the inner parapet beside the entry now fill the gaps at its foot.
    for i in range(4):
        brick('ash',7.54+i*.61,22.94,1.84,.62,.49,.397,0,.98)
    for i in range(67):
        x=u(6.39,9.43);y=u(19.68,22.77)
        if abs(x-8.19)<.91:continue
        d=u(.14,.66)
        shard(pick(['ash','grit','stone']),x,y,scree(x,y)+.078,d,d*.83,d*.73,u(0,tau),-17,12)
