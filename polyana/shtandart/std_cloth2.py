import sys
def grid(path, step, mat='Std_Cloth'):
    XL,XR,ZB,ZT=-43.0,43.0,134.0,252.0
    NX=round((XR-XL)/step); NZ=round((ZT-ZB)/step)
    with open(path,'w') as f:
        f.write("mtllib %s.mtl\no %s\n"%(path.split('/')[-1][:-4],mat))
        for j in range(NZ+1):
            for i in range(NX+1):
                f.write("v %.4f 0.0000 %.4f\n"%(XL+(XR-XL)*i/NX, ZB+(ZT-ZB)*j/NZ))
        for j in range(NZ+1):
            for i in range(NX+1): f.write("vt %.6f %.6f\n"%(i/NX,j/NZ))
        f.write("vn 0 -1 0\nusemtl %s\n"%mat)
        for j in range(NZ):
            for i in range(NX):
                a=j*(NX+1)+i+1; b=a+1; c=b+NX+1; d=a+NX+1
                tris=[(a,b,c),(a,c,d)] if (i+j)%2 else [(a,b,d),(b,c,d)]
                for t in tris: f.write("f %d/%d/1 %d/%d/1 %d/%d/1\n"%(t[0],t[0],t[1],t[1],t[2],t[2]))
    open(path[:-4]+'.mtl','w').write("newmtl %s\nKd 0.8 0.8 0.8\n"%mat)
    top=list(range(NZ*(NX+1), NZ*(NX+1)+NX+1))
    print(path, 'NX',NX,'NZ',NZ,'verts',(NX+1)*(NZ+1),'top',top[0],top[-1])
grid('std/SM_Std_ClothSim.obj',1.5)
grid('std/SM_Std_ClothRender.obj',0.6)
