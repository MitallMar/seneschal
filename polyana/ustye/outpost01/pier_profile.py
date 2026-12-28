"""One draw surface for a whole support, including its stepped foot and capital."""
def game_column(put):
    import numpy as np
    # z, half width, half depth, horizontal corner cut, UV height
    profile=[
     (.000,.477,.514,.048,.031),(.038,.510,.545,.062,.047),
     (.192,.510,.545,.047,.155),(.233,.477,.515,.044,.166),
     (.234,.413,.437,.035,.065),(.251,.429,.452,.036,.076),
     (.344,.426,.451,.033,.145),(.371,.398,.424,.028,.155),
     (.372,.357,.382,.036,.002),(.401,.363,.389,.036,.019),
     (.868,.369,.393,.032,.29),(1.296,.358,.384,.031,.541),
     (1.758,.365,.391,.027,.811),(2.071,.358,.389,.04,.987),
     (2.088,.351,.38,.034,.998),(2.092,.423,.451,.045,.243),
     (2.117,.448,.478,.049,.259),(2.217,.443,.481,.047,.339),
     (2.242,.421,.454,.049,.351),(2.243,.495,.521,.048,.651),
     (2.267,.522,.555,.057,.665),(2.374,.522,.556,.045,.728),
     (2.4,.502,.536,.049,.744)]
    verts=[];f=[];uv=[];rgb=[]
    for j,(z,x,y,b,v) in enumerate(profile):
        for i,(dx,dy) in enumerate([(-x+b,-y),(x-b,-y),(x,-y+b),(x,y-b),(x-b,y),(-x+b,y),(-x,y-b),(-x,-y+b)]):
            p=np.array((dx,dy,z))
            p+=np.sin(p[[2,0,1]]*18+i*5)*(.0038 if j not in (0,22) else .0003)
            verts.append(p)
            rgb.append([.349,.339,.321] if 8<=j<=14 else ([.57,.511,.427] if j<19 else [.863,.742,.59]))
            if not j:continue
            u0=8*(j-1)+i;u1=8*(j-1)+(i+1)%8
            f.extend([(u0,u1,u1+8),(u0,u1+8,u0+8)])
            lo=profile[j-1][4]
            if j in (4,8,15,19):lo=v-.023
            s=(i//2)*.24
            if i%2:s+=.222
            t=s+(.022 if i%2 else .222)
            uv.extend([[(s,lo),(t,lo),(t,v)],[(s,lo),(t,v),(s,v)]])
    last=8*(len(profile)-1)
    for i in range(1,7):
        f.extend([(0,i+1,i),(last,last+i,last+i+1)])
        for k in (-2,-1):
            uv.append([(.5+.39*verts[j][0],.51+.141*verts[j][1]) for j in f[k]])
    return put('Pier · game','course',np.array(verts),np.array(f),np.array(uv),np.array(rgb),1)
