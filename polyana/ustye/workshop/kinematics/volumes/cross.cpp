// Transverse triangle intersections on a reusable bind-space BVH.
// No coplanar overlap, incidence at vertices or neighbouring faces.
#include <algorithm>
#include <array>
#include <cmath>
#include <numeric>
#include <vector>

using V=std::array<double,3>;
using Face=std::array<int,3>;
V operator+(V a,V b){return {a[0]+b[0],a[1]+b[1],a[2]+b[2]};}
V operator-(V a,V b){return {a[0]-b[0],a[1]-b[1],a[2]-b[2]};}
V operator*(V a,double b){return {a[0]*b,a[1]*b,a[2]*b};}
double dot(V a,V b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
V cross(V a,V b){
    return {a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]};
}
struct Box {
    V lo,hi;
    Box add(Box b) const {
        Box a=*this;
        for(int i=0;i<3;i++){
            a.lo[i]=std::min(lo[i],b.lo[i]);
            a.hi[i]=std::max(hi[i],b.hi[i]);
        }
        return a;
    }
    bool meets(const Box& b) const {
        for(int i=0;i<3;i++) if(hi[i]<b.lo[i]||b.hi[i]<lo[i]) return false;
        return true;
    }
};

struct Hit { V p,diff; };
struct Row { double i,j,len,span; V p; };
struct Node { int start,end,left=-1,right=-1; Box box; };

struct Tree {
    std::vector<V> bind,mid;
    std::vector<Face> face;
    std::vector<int> order;
    std::vector<Node> nodes;
    std::vector<Box> boxes;
    const V *x;
    Row *rows;
    int count,capacity;
    Tree(const V *p,int nv,const Face *f,int n):bind(p,p+nv),mid(n),face(f,f+n),order(n),boxes(n) {
        std::iota(order.begin(),order.end(),0);
        for(int i=0;i<n;i++)mid[i]=(p[f[i][0]]+p[f[i][1]]+p[f[i][2]])*(1./3);
        split(0,n);
    }
    int split(int a,int b) {
        int id=(int)nodes.size();
        nodes.push_back({a,b});
        if(b-a>4){
            Box bounds{mid[order[a]],mid[order[a]]};
            for(int i=a+1;i<b;i++)bounds=bounds.add({mid[order[i]],mid[order[i]]});
            V size=bounds.hi-bounds.lo;
            int k=int(std::max_element(size.begin(),size.end())-size.begin());
            int m=(a+b)/2;
            std::nth_element(order.begin()+a,order.begin()+m,order.begin()+b,
                             [&](int i,int j){return mid[i][k]<mid[j][k];});
            int l=split(a,m),r=split(m,b);
            nodes[id].left=l; nodes[id].right=r;
        }
        return id;
    }
    void update() {
        for(int i=0;i<(int)face.size();i++){
            auto [a,b,c]=face[i];
            boxes[i]=Box{x[a],x[a]}.add({x[b],x[b]}).add({x[c],x[c]});
        }
        for(auto it=nodes.rbegin();it!=nodes.rend();it++){
            Node& n=*it;
            if(n.left>=0)n.box=nodes[n.left].box.add(nodes[n.right].box);
            else {
                n.box=boxes[order[n.start]];
                for(int i=n.start+1;i<n.end;i++)n.box=n.box.add(boxes[order[i]]);
            }
        }
    }
    // Slice each triangle by the other's plane. Overlap the two intervals
    // along the common line. Identical endpoints occur on mirrored limbs.
    bool slice(Face e,V normal,V origin,Hit *out) const {
        double h[3];
        for(int i=0;i<3;i++)h[i]=dot(x[e[i]]-origin,normal);
        if(std::min({h[0],h[1],h[2]})>=0 || std::max({h[0],h[1],h[2]})<=0)return false;
        int n=0;
        for(int i=0;i<3;i++){
            int j=(i+1)%3;
            if(h[i]==0) out[n++]={x[e[i]],bind[e[i]]};
            else if(h[i]*h[j]<0){
                double t=h[i]/(h[i]-h[j]);
                out[n++]={x[e[i]]*(1-t)+x[e[j]]*t,bind[e[i]]*(1-t)+bind[e[j]]*t};
            }
        }
        return n==2;
    }
    void test(int i,int j) {
        if(!boxes[i].meets(boxes[j]))return;
        Face a=face[i],b=face[j];
        for(int v:a)if(v==b[0]||v==b[1]||v==b[2])return;
        V na=cross(x[a[1]]-x[a[0]],x[a[2]]-x[a[0]]);
        V nb=cross(x[b[1]]-x[b[0]],x[b[2]]-x[b[0]]);
        Hit u[2],v[2];
        if(!slice(a,nb,x[b[0]],u)||!slice(b,na,x[a[0]],v))return;
        V axis=cross(na,nb);
        double norm=std::sqrt(dot(axis,axis));
        if(norm<1e-20)return;
        axis=axis*(1/norm);
        double ua=dot(u[0].p,axis),ub=dot(u[1].p,axis);
        double va=dot(v[0].p,axis),vb=dot(v[1].p,axis);
        double lo=std::max(std::min(ua,ub),std::min(va,vb));
        double hi=std::min(std::max(ua,ub),std::max(va,vb));
        if(hi-lo<=1e-7)return;
        double s=((lo+hi)*.5-ua)/(ub-ua),t=((lo+hi)*.5-va)/(vb-va);
        V delta=u[0].diff*(1-s)+u[1].diff*s-v[0].diff*(1-t)-v[1].diff*t;
        if(count<capacity)rows[count]={double(i),double(j),hi-lo,std::sqrt(dot(delta,delta)),u[0].p*(1-s)+u[1].p*s};
        count++;
    }
    void visit(int i,int j){
        auto &a=nodes[i],&b=nodes[j];
        if(!a.box.meets(b.box))return;
        if(i==j && a.left>=0){
            visit(a.left,a.left);visit(a.left,a.right);visit(a.right,a.right);
        } else if(a.left<0 && b.left<0) {
            for(int u=a.start;u<a.end;u++)
                for(int v=(i==j?u+1:b.start);v<b.end;v++)test(order[u],order[v]);
        } else if(b.left<0 || (a.left>=0 && a.end-a.start>=b.end-b.start)){
            visit(a.left,j); visit(a.right,j);
        } else {
            visit(i,b.left); visit(i,b.right);
        }
    }
};

#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C"
#endif

API Tree *make_tree(const V *p,int nv,const Face *f,int n){return new Tree(p,nv,f,n);}
API void free_tree(Tree *tree){delete tree;}
API int intersect(Tree *tree,const V *p,Row *rows,int capacity){
    static_assert(sizeof(Row)==7*sizeof(double));
    tree->x=p; tree->rows=rows; tree->capacity=capacity; tree->count=0;
    tree->update();tree->visit(0,0);
    return tree->count;
}
