
import sys, json, math
sys.path.insert(0, r'C:/Polyana/Blender/scripts')
import numpy as np, great_forest_plan as P
trees=json.load(open(r'C:/Polyana/Export/Terrain/great_forest_plan.json'))['trees']
xs,ys=P.grid(0.06,0.25); X,Y=np.meshgrid(xs,ys); Z=P.heights(X,Y,trees)   # \u043f\u043e\u043b\u043d\u0430\u044f \u0441\u0435\u0442\u043a\u0430 (\u0448\u0443\u043c \u043e\u0442 \u043c\u0438\u043d\u0438\u043c\u0443\u043c\u0430 \u0441\u0435\u0442\u043a\u0438)
def bil(x,y):
    i=np.clip(np.searchsorted(xs,x)-1,0,len(xs)-2); j=np.clip(np.searchsorted(ys,y)-1,0,len(ys)-2)
    fx=(x-xs[i])/(xs[i+1]-xs[i]); fy=(y-ys[j])/(ys[j+1]-ys[j])
    return (Z[j,i]*(1-fx)*(1-fy)+Z[j,i+1]*fx*(1-fy)+Z[j+1,i]*(1-fx)*fy+Z[j+1,i+1]*fx*fy)
CX,CY,YAW=-3.0,-1.5,65.0
ps=math.radians(YAW); c,s=math.cos(ps),math.sin(ps)
st=0.05; half=5.0; n=int(2*half/st)+1
u=np.linspace(-half,half,n); U,V=np.meshgrid(u,u)          # \u0441\u0442\u0440\u043e\u043a\u0438 = \u043b\u043e\u043a\u0430\u043b\u044c\u043d\u0430\u044f Y, \u0441\u0442\u043e\u043b\u0431\u0446\u044b = \u043b\u043e\u043a\u0430\u043b\u044c\u043d\u0430\u044f X
WX=CX+U*c-V*s; WY=CY+U*s+V*c
G=bil(WX.ravel(),WY.ravel()).reshape(n,n)
r=np.hypot(U,V); ring=(np.abs(r-2.4)<0.05)
base=float(G[ring].mean())
out=dict(cx=CX,cy=CY,yaw_deg=YAW,base_z_cm=round(base*100,2),step_cm=st*100,half_cm=half*100,
         dz_cm=np.round((G-base)*100,2).tolist(),note='rows = local Y, cols = local X, from -half to +half; dz relative to base')
json.dump(out,open(r'C:/Polyana/Export/Tent_GF/tent_ground.json','w'))
print('RES base_cm', round(base*100,2), 'ring2.4', round(float((G[ring]-base).min()*100),1), round(float((G[ring]-base).max()*100),1), 'r4.3', round(float((G[np.abs(r-4.3)<0.05]-base).min()*100),1), round(float((G[np.abs(r-4.3)<0.05]-base).max()*100),1), 'center', round(float(G[n//2,n//2]-base)*100,1))
