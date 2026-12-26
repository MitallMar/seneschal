// Interpolate the donor's original paint coordinates, without touching its geometry.
#include <cstdio>
#include <vector>
#include <cmath>
#include <algorithm>
#include <cassert>
using namespace std;
struct Pt {float x,y,z,nx,ny,nz,tx,ty,tz,sgn,u,v,s,t,arc,span,curv;int id,mat,part;};
struct Tri { Pt a,b,c; };
struct Pix {float x,y,z,nx,ny,nz,u,v,s,t,arc,span,curv,mat=-1,part=-1;};
static_assert(sizeof(Tri)==240);
int main(int argc,char** argv){
    assert(argc==4);
    FILE* in=fopen(argv[1],"rb"); assert(in);
    int mode=atoi(argv[2]);
    int W=mode?1536:2048,H=mode?896:2048;
    vector<Pix> px(W*H);
    vector<float> depth(W*H,-1000.f);
    int n=0,conflict=0;
    for(Tri q;fread(&q,sizeof(q),1,in);){
        auto [a,b,c]=q;
        n++;
        if(mode==1&&(a.part==8||a.part==9||a.mat==19))continue;
        if(mode==3&&a.part!=8)continue;
        auto proj=[mode,W,H](const Pt& p){
            if(mode==1||mode==2)return pair{(W-1)*.5f-(p.y+.035f)*612.f,(H-1)*.5f+(.555f-p.z)*612.f};
            if(mode==3)return pair{(W-1)*.5f-(p.y-.34f)*2110.f,(H-1)*.5f+(.924f-p.z)*2110.f};
            return pair{p.s*W-.5f,(1-p.t)*H-.5f};
        };
        auto [xa,ya]=proj(a);auto [xb,yb]=proj(b);auto [xc,yc]=proj(c);
        float dx=xb-xa,dy=yb-ya,ex=xc-xa,ey=yc-ya,det=dx*ey-dy*ex;
        if(fabs(det)<1e-10f)continue;
        int x0=max(0,(int)ceil(min({xa,xb,xc}))),x1=min(W-1,(int)floor(max({xa,xb,xc})));
        int y0=max(0,(int)ceil(min({ya,yb,yc}))),y1=min(H-1,(int)floor(max({ya,yb,yc})));
        for(int y=y0;y<=y1;y++) for(int x=x0;x<=x1;x++){
            float j=((x-xa)*ey-(y-ya)*ex)/det,k=(dx*(y-ya)-dy*(x-xa))/det,i=1-j-k;
            if(min({i,j,k})<-.00001f)continue;
            #define V(m) (i*a.m+j*b.m+k*c.m)
            int r=y*W+x;
            if(mode&&depth[r]>-V(x))continue;
            if(!mode&&px[r].mat>=0&&fabs(px[r].y-V(y))>.0005f)conflict++;
            depth[r]=-V(x);
            px[r]={V(x),V(y),V(z),V(nx),V(ny),V(nz),V(u),V(v),V(s),V(t),V(arc),V(span),V(curv),float(a.mat),float(a.part)};
            #undef V
        }
    }
    fclose(in);
    printf("surface mode=%d, source faces=%d, conflicting pixels=%d\n",mode,n,conflict);
    assert(n==36924&&conflict<5);
    FILE* out=fopen(argv[3],"wb");assert(out);assert(fwrite(px.data(),sizeof(Pix),px.size(),out)==px.size());fclose(out);
}
