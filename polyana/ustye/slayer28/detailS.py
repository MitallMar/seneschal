# Additional heart of the collar, flush shoulders, peened washers and turned lines.
emit('GuardBridge', [(0.3765, [(-.102,-.023),(.102,-.023),(.102,.023),(-.102,.023)]),
                     (0.394, [(-.102,-.023),(.102,-.023),(.102,.023),(-.102,.023)])])
for label,z,r in [('A',.083,.0269),('B',.102,.0253),('C',.351,.0261),('D',.372,.0252)]:
    emit('GuardBead'+label, [(z+dz,circle(r+dr,40)) for dz,dr in [(-.0017,-.001),(-.0009,.00045),(.0009,.00045),(.0017,-.001)]])
for side in [-1,1]:
    for j in range(7):
        a=(j+1)*pi/8
        if j==3 and side<0:continue
        x=.084*cos(a)
        z=.377+.081*sin(a)
        emit('StudOuter'+('A' if side<0 else 'B')+str(j),
             [(0,circle(.0042,16)),(.0022,circle(.0042,16)),(.0033,circle(.0029,16)),(.0038,circle(.0016,16))],
             rot(-90*side,0,0),mv(x,.039*side,z))
emit('PommelStep',[(z,octa(w)) for z,w in [(.016,.040),(.017,.042),(.019,.042),(.020,.040)]])
