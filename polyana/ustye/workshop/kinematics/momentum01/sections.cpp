// Signed axial gaps between two projected triangle soups.
// Find one supporting point pair per region. The maximum over an intersection
// polygon occurs at a vertex of either triangle or a crossing of projected edges.
#include <algorithm>
#include <cmath>
#include <vector>
#include <cstdint>
using std::max;
using std::min;
struct Vec {
    double x,y,z;
    Vec operator-(Vec b)const{return {x-b.x,y-b.y,z-b.z};}
};
double area(Vec a, Vec b){return a.x*b.y-a.y*b.x;}
struct Tri {
    Vec p[3];
    int32_t group;
    double x0,x1,y0,y1,z0,z1;
    Tri(const Vec* v, const int32_t* f){
        for(int i=0;i<3;i++) p[i]=v[f[i]];
        group=f[3];
        x0=min({p[0].x,p[1].x,p[2].x});x1=max({p[0].x,p[1].x,p[2].x});
        y0=min({p[0].y,p[1].y,p[2].y});y1=max({p[0].y,p[1].y,p[2].y});
        z0=min({p[0].z,p[1].z,p[2].z});z1=max({p[0].z,p[1].z,p[2].z});
    }
    bool project(Vec a,double* w,double& h)const{
        if(a.x<x0 || a.x>x1 || a.y<y0 || a.y>y1)return false;
        Vec d=p[1]-p[0], e=p[2]-p[0], r=a-p[0];
        double det=area(d,e);
        if(std::abs(det)<1.e-16)return false;
        w[1]=area(r,e)/det;w[2]=area(d,r)/det;w[0]=1.-w[1]-w[2];
        if(min({w[0],w[1],w[2]}) < -1.e-10)return false;
        h=p[0].z+d.z*w[1]+e.z*w[2];
        return true;
    }
};
static void check(const Tri& a,const Tri& b,int i,int j,double* best){
    if(a.z0-b.z1>=*best || a.x1<b.x0||a.x0>b.x1||a.y1<b.y0||a.y0>b.y1)return;
    auto save = [&](double d, const double* u,const double* v) {
        if(d>=*best)return;
        best[0]=d;best[1]=i;best[2]=j;
        for(int k=0;k<3;k++){best[3+k]=u[k];best[6+k]=v[k];}
    };
    for(int k=0;k<3;k++){
        double u[3]={},v[3],h;
        u[k]=1;
        if(b.project(a.p[k],v,h))save(a.p[k].z-h,u,v);
        if(a.project(b.p[k],v,h))save(h-b.p[k].z,v,u);
    }
    for(int k=0;k<3;k++)for(int l=0;l<3;l++){
        Vec d=a.p[(k+1)%3]-a.p[k],e=b.p[(l+1)%3]-b.p[l],r=b.p[l]-a.p[k];
        double det=area(d,e);
        if(std::abs(det)<1.e-16)continue;
        double s=area(r,e)/det,t=area(r,d)/det;
        if(s<0||s>1||t<0||t>1)continue;
        double u[3]={},v[3]={};
        u[k]=1-s;u[(k+1)%3]=s;v[l]=1-t;v[(l+1)%3]=t;
        save(-r.z+s*d.z-t*e.z,u,v);
    }
}
#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C"
#endif
API int sections(const Vec* av,const Vec* bv,const int32_t* fa,int na,
                 const int32_t* fb,int nb,double* out,int groups){
    std::vector<Tri> b;
    for(int j=0;j<nb;j++){
        b.emplace_back(bv,fb+4*j);
        if(b.back().group < 0 || b.back().group >= groups)return -1;
    }
    for(int i=0;i<na;i++){
        Tri a(av,fa+4*i);
        if(a.group<0||a.group>=groups)return -1;
        for(int j=0;j<nb;j++)
            check(a,b[j],i,j,out+9*(groups*a.group+b[j].group));
    }
    return 0;
}
