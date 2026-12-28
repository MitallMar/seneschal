prism_y('GuardBridge',[(-103,376.5),(103,376.5),(103,394),(-103,394)],-22.8,22.8)
for i,(z,r) in enumerate([(65,26),(76,21.5),(368,22.4),(374,24.8)]):
    lathe('GuardBead'+str(i),[(r-1.6,z-1.35),(r+.5,z-.75),(r+.5,z+.75),(r-1.6,z+1.35)],40)
for side in [-1,1]:
    for j in range(5):
        a=(j+2)*math.pi/8
        if j==2 and side<0:continue
        x=85*math.cos(a)
        z=377+82*math.sin(a)
        stud_y('StudArch'+('A' if side<0 else 'B')+str(j),x,z,3.8,*sorted([36*side,40*side]),20)
lathe('PommelStep',[(40/ca,16),(42/ca,17),(42/ca,19),(40/ca,20)],8,math.pi/8)
# Round the raised lip of each band and recess its trailing edge.
for i in range(12):
    o=bpy.data.objects['WrapTurn%02d'%(i+1)]
    bm=o.data
    V,F=[],[]
    seg=48
    base=81+i*23.8
    for j in range(seg):
        a=2*math.pi*j/seg
        for radius,dz in [(17.95,0),(19.65,0),(20.95,1.3),(21.15,2.4),(20.72,4.0),(20.28,19.5),(19.78,22.3),(18.93,24.4),(17.95,24.4)]:
            x=radius*math.cos(a);y=radius*math.sin(a)
            V.append((x*.001,y*.001,(base+dz+.26*x+.33*math.sin(3*a+i*.51))*.001))
        for k in range(9):
            b=j*9; c=((j+1)%seg)*9
            F.append((b+k,c+k,c+(k+1)%9,b+(k+1)%9))
    bm.clear_geometry()
    bm.from_pydata(V,[],F)
    bm.update()
# Keep the oblique start and end of the leather inside the metal flares.
for label,profile in [('Lower',[(21,74),(22.4,76),(22.1,83),(22.7,85),(22.7,86),(21.7,87)]),
                      ('Upper',[(21.8,361),(22.7,362),(22.7,364),(22.1,365),(22.2,369),(21.7,370)])]:
    lathe('GuardLip'+label,profile,40)
