// Refit a rest-space BVH for each sample. Detect open, transverse surface
// crossings between non-neighbour triangles. Coplanar contact is not a crossing.
#include <algorithm>
#include <array>
#include <cmath>
#include <numeric>
#include <vector>
#include <cstdint>
using namespace std;
using P = array<double,3>;
using Face = array<int,3>;
static P operator-(P a, P b) {return {a[0]-b[0],a[1]-b[1],a[2]-b[2]};}
static P cross(P a,P b){
    return {a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]};
}
static double dot(P a,P b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
struct Box {
    P lo={1e30,1e30,1e30},hi={-1e30,-1e30,-1e30};
    void add(P p){
        for(int i=0;i<3;i++){lo[i]=min(lo[i],p[i]);hi[i]=max(hi[i],p[i]);}
    }
    bool hit(const Box &b)const{
        for(int i=0;i<3;i++) if(lo[i]>b.hi[i]||hi[i]<b.lo[i]) return false;
        return true;
    }
};
static bool pierces(const P* p,Face a,Face b){
    const P x=p[b[0]],v=p[b[1]]-x,w=p[b[2]]-x,n=cross(v,w);
    double d[3];
    for(int k=0;k<3;k++) d[k]=dot(p[a[k]]-x,n);
    for(int k=0;k<3;k++){
        int r=(k+1)%3;
        if(d[k]*d[r]>=0) continue;
        double t=d[k]/(d[k]-d[r]);
        P q;
        for(int i=0;i<3;i++)q[i]=p[a[k]][i]+t*(p[a[r]][i]-p[a[k]][i])-x[i];
        double u=dot(n,cross(q,w)),s=dot(n,cross(v,q)),nn=dot(n,n);
        if(min(u,min(s,nn-u-s))>1.e-7*nn)return true;
    }
    return false;
}
struct Node {int start,end,l=-1,r=-1; Box b;};
struct Tree{
    const Face* face;
    const P* points;
    const int* weld;
    vector<Node> nodes;
    vector<Box> boxes;
    vector<int> order;
    int count,capacity,frame;
    int* results;
    int split(int a,int b){
        int i=int(nodes.size());
        nodes.push_back({a,b});
        if(b-a<=5)return i;
        Box box;
        for(int j=a;j<b;j++)for(int k:face[order[j]])box.add(points[k]);
        auto width=box.hi-box.lo;
        int k=int(max_element(width.begin(),width.end())-width.begin());
        int m=(a+b)/2;
        auto at=[&](int t){Face f=face[t];return points[f[0]][k]+points[f[1]][k]+points[f[2]][k];};
        nth_element(order.begin()+a,order.begin()+m,order.begin()+b,[&](int x,int y){return at(x)<at(y);});
        int l=split(a,m),r=split(m,b);
        nodes[i].l=l;nodes[i].r=r;
        return i;
    }
    void refit(){
        for(int i=int(nodes.size())-1;i>=0;i--){
            Node& n=nodes[i];
            n.b=Box();
            if(n.l<0){
                for(int j=n.start;j<n.end;j++){
                    int t=order[j];
                    Box b;
                    for(int k:face[t])b.add(points[k]);
                    boxes[t]=b;
                    n.b.add(b.lo);n.b.add(b.hi);
                }
            }else{
                n.b=nodes[n.l].b;
                n.b.add(nodes[n.r].b.lo);n.b.add(nodes[n.r].b.hi);
            }
        }
    }
    void walk(int i,int j){
        auto &a=nodes[i],&b=nodes[j];
        if(!a.b.hit(b.b))return;
        if(i==j && a.l>=0){
            walk(a.l,a.l);walk(a.l,a.r);walk(a.r,a.r);
        }else if(a.l>=0 && a.end-a.start>=b.end-b.start){
            walk(a.l,j);walk(a.r,j);
        }else if(b.l>=0){
            walk(i,b.l);walk(i,b.r);
        }else{
            for(int u=a.start;u<a.end;u++)
            for(int v=(i==j?u+1:b.start);v<b.end;v++){
                int x=order[u],y=order[v];
                if(!boxes[x].hit(boxes[y]))continue;
                bool adjacent=false;
                for(int e:face[x])for(int f:face[y])adjacent|=(weld[e]==weld[f]);
                if(adjacent)continue;
                if(pierces(points,face[x],face[y])||pierces(points,face[y],face[x])){
                    if(count<capacity){
                        results[3*count]=frame;
                        results[3*count+1]=min(x,y);
                        results[3*count+2]=max(x,y);
                    }
                    count++;
                }
            }
        }
    }
};
#ifdef _WIN32
#define API __declspec(dllexport)
#else
#define API
#endif
extern "C" API int intersections(const P* rest,const Face* faces,const int* weld,int nf,int nv,
                                   const P* frames,int n,int* out,int capacity){
    Tree t{};
    t.face=faces;t.weld=weld;t.points=rest;t.results=out;t.capacity=capacity;
    t.order.resize(nf);iota(t.order.begin(),t.order.end(),0);
    t.boxes.resize(nf);t.nodes.reserve(nf);
    t.split(0,nf);
    for(t.frame=0;t.frame<n;t.frame++){
        t.points=frames+int64_t(nv)*t.frame;
        t.refit();
        t.walk(0,0);
    }
    return t.count;
}
