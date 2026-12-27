// Orthographic, pixel centres at (i+0.5,j+0.5), larger depth is nearer.
// Face indices are never sent to the reader. They are labels for training and scoring.
#include <algorithm>
#include <cmath>
#include <vector>
#include <cstdint>
using namespace std;

extern "C" __declspec(dllexport) void draw(
    int n,int nt,int side,const double* xyz,const int* tri,const double* cam,
    const uint8_t* parts,const uint8_t* palette,uint8_t* image,int* ids) {
    struct Vec {double x,y,z;};
    vector<Vec> p(n);
    const int size=side*side;
    vector<double> depth(size,-1e20);
    fill(ids,ids+size,-1);
    for(int j=0;j<n;++j) {
        auto a=xyz+3*j;
        auto proj=[&](int i){auto b=cam+i*4;return b[0]*a[0]+b[1]*a[1]+b[2]*a[2]+b[3];};
        p[j]={proj(0)-.5,proj(1)-.5,proj(2)};
    }
    vector<uint8_t> rgb(3*nt);
    for(int j=0;j<nt;++j){
        auto t=tri+3*j;
        auto a=p[t[0]],b=p[t[1]],c=p[t[2]];
        int x0=max(0,(int)ceil(min(a.x,min(b.x,c.x)))), x1=min(side-1,(int)floor(max(a.x,max(b.x,c.x))));
        int y0=max(0,(int)ceil(min(a.y,min(b.y,c.y)))), y1=min(side-1,(int)floor(max(a.y,max(b.y,c.y))));
        if(x0>x1 || y0>y1)continue;
        Vec u{b.x-a.x,b.y-a.y,b.z-a.z},v{c.x-a.x,c.y-a.y,c.z-a.z};
        double det=u.x*v.y-u.y*v.x;
        if(abs(det)<1e-10)continue;
        double inv=1./det;
        // A broad white fill and a soft overhead key. No UVs or encoded joint locations.
        double nx=(u.y*v.z-u.z*v.y)*inv, ny=(u.z*v.x-u.x*v.z)*inv;
        double shade=.84+.16*clamp((.72-.33*nx-.61*ny)/sqrt(1.+nx*nx+ny*ny),-1.,1.);
        for(int k=0;k<3;++k)rgb[3*j+k]=(uint8_t)(palette[3*parts[j]+k]*shade+.5);
        for(int y=y0;y<=y1;++y)for(int x=x0;x<=x1;++x){
            double s=((x-a.x)*v.y-(y-a.y)*v.x)*inv;
            double r=((y-a.y)*u.x-(x-a.x)*u.y)*inv;
            if(s<0||r<0||s+r>1)continue;
            double z=a.z+s*u.z+r*v.z;
            int i=y*side+x;
            if(z>depth[i]){ids[i]=j;depth[i]=z;}
        }
    }
    for(int i=0;i<size;++i){
        int j=ids[i];
        if(j>=0)for(int k=0;k<3;++k)image[3*i+k]=rgb[3*j+k];
        else {image[3*i]=48;image[3*i+1]=39;image[3*i+2]=34;}
    }
}
