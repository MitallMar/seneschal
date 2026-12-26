// Hound M2-1. CPU bake in metre space. All interpolation happens in rest pose.
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <numeric>
using namespace std;
constexpr float tau=6.28318530718f;
struct V {
    float x,y,z;
    float &operator[](int i){return (&x)[i];}
    float operator[](int i)const{return (&x)[i];}
    V operator+(V a)const{return {x+a.x,y+a.y,z+a.z};}
    V operator-(V a)const{return {x-a.x,y-a.y,z-a.z};}
    V operator*(V a)const{return {x*a.x,y*a.y,z*a.z};}
    V operator*(float f)const{return {x*f,y*f,z*f};}
    V operator/(float f)const{return *this*(1.f/f);}
};
inline V operator*(float f,V a){return a*f;}
inline V gray(float f){return {f,f,f};}
inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
inline float len2(V a){return dot(a,a);}
inline float len(V a){return sqrtf(len2(a));}
inline V unit(V a){return a/max(1e-14f,len(a));}
inline V vmin(V a,V b){return {min(a.x,b.x),min(a.y,b.y),min(a.z,b.z)};}
inline V vmax(V a,V b){return {max(a.x,b.x),max(a.y,b.y),max(a.z,b.z)};}
inline V inv(V a){return {1/(a.x+1e-18f),1/(a.y+1e-18f),1/(a.z+1e-18f)};}
inline float sat(float x){return min(1.f,max(0.f,x));}
inline float cubic(float x){x=sat(x);return x*x*(3-2*x);}
inline float ramp(float a,float b,float x){return cubic((x-a)/(b-a));}
inline float gauss(float x){return expf(-x*x);}
template<typename T> inline T mix(T a,T b,float x){return a+(b-a)*x;}
inline float frac(float x){return x-floorf(x);}
inline uint32_t hash31(int x,int y,int z){
    uint32_t h=uint32_t(x)*73856093u ^ uint32_t(y)*19349663u ^ uint32_t(z)*83492791u;
    h^=h>>16; h*=0x7feb352du; h^=h>>15; h*=0x846ca68bu; return h^(h>>16);
}
inline float randf(uint32_t h){return float(h>>8)*(1.f/16777216);}
inline float nval(int x,int y,int z){return randf(hash31(x,y,z))*2-1;}
// Continuous underpaint plus crisp, skewed triangular facets.
inline float noise(V p,float round=.75f){
    int i=(int)floorf(p.x),j=(int)floorf(p.y),k=(int)floorf(p.z);
    float x=p.x-i,y=p.y-j,z=p.z-k;
    x=mix(x,cubic(x),round); y=mix(y,cubic(y),round); z=mix(z,cubic(z),round);
    return mix(mix(mix(nval(i,j,k),nval(i+1,j,k),x),mix(nval(i,j+1,k),nval(i+1,j+1,k),x),y),
               mix(mix(nval(i,j,k+1),nval(i+1,j,k+1),x),mix(nval(i,j+1,k+1),nval(i+1,j+1,k+1),x),y),z);
}
inline V frame(V n) {return unit(cross(abs(n.z)<.87f?V{0,0,1}:V{0,1,0},n));}
inline float facet(V p) {
    // Piecewise linear tetrahedra, offset by cell to vary brush pressure.
    p.x+=.34f*p.y; p.z-=.21f*p.x; p.y+=.16f*p.z;
    int i=(int)floorf(p.x),j=(int)floorf(p.y),k=(int)floorf(p.z);
    V a{p.x-i,p.y-j,p.z-k};
    int u=a.x>=a.y?0:1, v=1-u, w=2;
    if(a[w]>a[u]){v=u;u=w;w=1-v;}
    else if(a[w]>a[v]) swap(v,w);
    int s[]={i,j,k};
    auto next=[&](int dim){s[dim]++; return nval(s[0],s[1],s[2]);};
    float x=nval(i,j,k),y=next(u),z=next(v),o=next(w);
    return x*(1-a[u])+y*(a[u]-a[v])+z*(a[v]-a[w])+o*a[w]+.11f*(y+z);
}
struct Hit {float t; int id=-1; float u=0,v=0;};
struct Tri {V p,q,r,cent; int id;};
struct Node {V lo,hi; int a,b,start,count;};
struct BVH {
    vector<Tri> ts;
    vector<Node> nodes;
    void push(V a,V b,V c,int i){ts.push_back({a,b-a,c-a,(a+b+c)/3,i});}
    int build(int s=0,int e=-1){
        if(e==-1)e=int(ts.size());
        Node n{gray(1e9),gray(-1e9),0,0,s,e-s};
        for(int i=s;i<e;i++){
            const Tri& t=ts[i];
            n.lo=vmin(n.lo,t.p+vmin({},vmin(t.q,t.r)));n.hi=vmax(n.hi,t.p+vmax({},vmax(t.q,t.r)));
        }
        n.lo=n.lo-gray(1e-6f);n.hi=n.hi+gray(1e-6f);
        int k=int(nodes.size());nodes.push_back(n);
        if(e-s>7){
            int m=(s+e)/2;
            V d=n.hi-n.lo;int axis=d.x>d.y?0:1;if(d.z>d[axis])axis=2;
            nth_element(ts.begin()+s,ts.begin()+m,ts.begin()+e,[&](const Tri&a,const Tri&b){return a.cent[axis]<b.cent[axis];});
            n.count=0;n.a=build(s,m);n.b=build(m,e);nodes[k]=n;
        }
        return k;
    }
    void trace(V p,V d,V id,Hit& h,int k=0)const{
        auto& n=nodes[k];
        V a=(n.lo-p)*id, b=(n.hi-p)*id, l=vmin(a,b), r=vmax(a,b);
        if(max(max(l.x,l.y),max(l.z,0.f))>min(min(r.x,r.y),min(r.z,h.t)))return;
        if(!n.count){trace(p,d,id,h,n.a);trace(p,d,id,h,n.b);return;}
        for(int i=n.start;i<n.start+n.count;i++){
            auto& t=ts[i]; V g=cross(d,t.r);
            float det=dot(t.q,g); if(abs(det)<1e-14f) continue;
            float di=1/det;
            V po=p-t.p;
            float u=dot(po,g)*di; if(u<0||u>1)continue;
            V w=cross(po,t.q);
            float v=dot(d,w)*di;if(v<0||u+v>1)continue;
            float m=dot(t.r,w)*di;
            if(m>1e-5f&&m<h.t) h={m,t.id,u,v};
        }
    }
    float visibility(V p,V n,int rays,float rad=.075f)const{
        V x=frame(n),y=cross(n,x);
        float occlusion=0;
        for(int i=0;i<rays;i++){
            float r=sqrtf((i+.5f)/rays),a=i*2.39996323f;
            V d=x*(cosf(a)*r)+y*(sinf(a)*r)+n*sqrtf(1-r*r);
            Hit h{rad};trace(p+n*.00032f,d,inv(d),h);
            occlusion+=ramp(rad,.0015f,h.t);
        }
        return sat(1-occlusion/rays);
    }
};
