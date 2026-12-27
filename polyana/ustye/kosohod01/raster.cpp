// Scan-convert an editable cage or a sculpt. Inputs are in pixel-centre coordinates.
// Store triangle and barycentric coordinates, independent of any shader or engine.
#include <algorithm>
#include <cmath>
#include <cstdint>
using namespace std;
struct P {double x,y,z;};
struct Pixel {int id;float b,c,z;};
extern "C" __declspec(dllexport) int scan(const P *tri, int count, Pixel *out, int w, int h, int view) {
    fill_n(out,w*h,Pixel{-1,0,0,-1.e30f});
    int cover=0;
    for(int t=0;t<count;t++){
        const P &a=tri[3*t], &b=tri[3*t+1], &c=tri[3*t+2];
        double ux=b.x-a.x,uy=b.y-a.y,vx=c.x-a.x,vy=c.y-a.y;
        double det=ux*vy-uy*vx;
        if(abs(det)<1.e-14){if(!view)return -1;continue;}
        int xmin=max(0,(int)ceil(min({a.x,b.x,c.x})-1.e-8));
        int xmax=min(w-1,(int)floor(max({a.x,b.x,c.x})+1.e-8));
        int ymin=max(0,(int)ceil(min({a.y,b.y,c.y})-1.e-8));
        int ymax=min(h-1,(int)floor(max({a.y,b.y,c.y})+1.e-8));
        for(int y=ymin;y<=ymax;++y)for(int x=xmin;x<=xmax;++x){
            double s=((x-a.x)*vy-(y-a.y)*vx)/det;
            double r=((y-a.y)*ux-(x-a.x)*uy)/det;
            double m=min({s,r,1-s-r});
            if(m < -1.e-9)continue;
            Pixel &dst=out[w*y+x];
            double z=view? a.z+s*(b.z-a.z)+r*(c.z-a.z):m;
            if(dst.id!=-1 && !view && min(z,(double)dst.z)>1.e-7)++cover;
            if(z>dst.z)dst={t,(float)s,(float)r,(float)z};
        }
    }
    return cover;
}
