#include "paint.h"
#include <chrono>
#include <string>
struct Vertex {
    V p,n,t;
    float sign,u,v,x,y,arc,span,curve;
    int id,mat,part;
};
struct Fac { Vertex a,b,c; };
struct C {uint8_t r,g,b;};
struct Sample { C rgb,nrm,orm,layers,detail,toolNormal; };
struct CrestPoint { V n,b; float anatomy,tool; V p;float x,y; };
struct CrestFace { CrestPoint a,b,c; };
struct Transfer { V n;float anatomy,tool; };
struct Pixel { int fi=-1;float b=0,c=0; };
C colour(V a){
    auto f=[](float x){return uint8_t(min(255.f,max(0.f,x+.5f)));};
    return {f(a.x),f(a.y),f(a.z)};
}
template<typename T> vector<T> readbin(const string& path){
    FILE* f=fopen(path.c_str(),"rb");if(!f){perror(path.c_str()); exit(1);}
    fseek(f,0,SEEK_END); auto size=ftell(f);rewind(f);
    if(size%sizeof(T)){fprintf(stderr,"bad size %ld\n",size);exit(1);}
    vector<T> data(size/sizeof(T));
    if(fread(data.data(),sizeof(T),data.size(),f)!=data.size())exit(1);
    fclose(f);return data;
}
void save(const string& path,vector<C>& data){
    FILE* f=fopen(path.c_str(),"wb");if(!f){perror(path.c_str());exit(1);}
    if(fwrite(data.data(),sizeof(C),data.size(),f)!=data.size())exit(1);
    fclose(f);
}
int main(int argc,char** argv){
    if(argc<4||argc>5){fprintf(stderr,"bake folder resolution rays [sculpt]\n");return 2;}
    string dir=string(argv[1])+"/";
    int W=atoi(argv[2]), rays=atoi(argv[3]), S=W*W;
    if(W<128||W>8192||rays<1)return 2;
    auto start=chrono::steady_clock::now();
    auto sec=[&](){return chrono::duration<double>(chrono::steady_clock::now()-start).count();};
    auto fs=readbin<Fac>(dir+"model.bin");
    int N=int(fs.size());
    BVH tree;
    vector<Vertex> points;
    vector<Pixel> raster(S);
    int covered=0,overlap=0;
    for(int i=0;i<N;i++){
        auto& [a,b,c]=fs[i];
        tree.push(a.p,b.p,c.p,i);
        for(auto* q:{&a,&b,&c}){
            q->x=q->x*W-.5f; q->y=(1-q->y)*W-.5f;
            if(q->id>=int(points.size()))points.resize(q->id+1);
            points[q->id]=*q;
        }
        int x0=max(0,(int)ceil(min({a.x,b.x,c.x}))),x1=min(W-1,(int)floor(max({a.x,b.x,c.x})));
        int y0=max(0,(int)ceil(min({a.y,b.y,c.y}))),y1=min(W-1,(int)floor(max({a.y,b.y,c.y})));
        double xB=b.x-a.x, yB=b.y-a.y, xC=c.x-a.x, yC=c.y-a.y, area=xB*yC-yB*xC;
        if(abs(area)<1e-12){fprintf(stderr,"degenerate UV %d\n",i);return 1;}
        for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
            double X=x-a.x,Y=y-a.y;
            float j=float((X*yC-Y*xC)/area),k=float((Y*xB-X*yB)/area);
            if(j<-.00001f||k<-.00001f||j+k>1.00001f)continue;
            auto& out=raster[y*W+x];
            if(out.fi!=-1){
                if(min({j,k,1-j-k,out.b,out.c,1-out.b-out.c})>.0001f)overlap++;
            }else covered++;
            out={i,j,k};
        }
    }
    printf("raster %d px, %d faces, %zu vertices, %.3f%% fill, overlap %d, %.2fs\n",W,N,points.size(),100.*covered/S,overlap,sec());fflush(stdout);
    if(overlap>0)return 5;
    tree.build();
    vector<float> ao(points.size());
    #pragma omp parallel for schedule(dynamic,128) num_threads(2)
    for(int i=0;i<(int)points.size();i++)ao[i]=tree.visibility(points[i].p,points[i].n,rays);
    printf("visibility %.2fs\n",sec());fflush(stdout);
    vector<Transfer> relief;
    if(argc==5){
        if(string(argv[4])!="sculpt")return 2;
        relief.resize(S);
        auto hi=readbin<CrestFace>(dir+"sculpt.bin");
        int hits=0,far=0;
        float maxError=0;
        double meanError=0;
        // Exact chart correspondence avoids ray hits on a neighbouring blade,
        // inside a jaw or on a nearer eyelid. Position error guards against
        // accidentally mixing different revisions of the atlas.
        for(auto& [a,b,c]:hi){
            for(auto* q:{&a,&b,&c}){q->x=q->x*W-.5f;q->y=(1-q->y)*W-.5f;}
            int x0=max(0,(int)ceil(min({a.x,b.x,c.x}))),x1=min(W-1,(int)floor(max({a.x,b.x,c.x})));
            int y0=max(0,(int)ceil(min({a.y,b.y,c.y}))),y1=min(W-1,(int)floor(max({a.y,b.y,c.y})));
            double xB=b.x-a.x,yB=b.y-a.y,xC=c.x-a.x,yC=c.y-a.y,area=xB*yC-yB*xC;
            if(abs(area)<1e-12)continue;
            for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
                int pix=y*W+x;
                const Pixel& z=raster[pix];
                if(z.fi<0||len2(relief[pix].n)>.5f)continue;
                double X=x-a.x,Y=y-a.y;
                float j=float((X*yC-Y*xC)/area),k=float((Y*xB-X*yB)/area),i=1-j-k;
                if(min(i,min(j,k))<-.00001f)continue;
                const auto& f=fs[z.fi];float r=1-z.b-z.c;
                V P=f.a.p*r+f.b.p*z.b+f.c.p*z.c;
                V N=unit(f.a.n*r+f.b.n*z.b+f.c.n*z.c);
                V high=unit(a.n*i+b.n*j+c.n*k),smooth=unit(a.b*i+b.b*j+c.b*k);
                float diff=len(P-(a.p*i+b.p*j+c.p*k));
                maxError=max(maxError,diff);
                meanError+=diff;
                if(diff>.02f)far++;
                if(diff>.035f)continue;
                float weight=ramp(.1f,.75f,dot(N,smooth));
                V corrected=unit(N+((smooth-N)*.52f+(high-smooth)*.88f)*weight);
                relief[pix]={corrected,a.anatomy*i+b.anatomy*j+c.anatomy*k,a.tool*i+b.tool*j+c.tool*k};
                hits++;
            }
        }
        printf("master %zu faces, %d/%d transferred, far %d, mean %.3f mm, max %.3f mm, %.2fs\n",
               hi.size(),hits,covered,far,1000*meanError/max(1,hits),1000*maxError,sec());fflush(stdout);
        if(hits<covered*.992f||far>covered*.0008f||meanError/max(1,hits)>.005)return 6;
    }
    vector<Sample> out(S);
    vector<float> height(S);
    #pragma omp parallel for schedule(dynamic,4096) num_threads(2)
    for(int pix=0;pix<S;pix++){
        auto z=raster[pix];if(z.fi<0)continue;
        auto& [a,b,c]=fs[z.fi];float j=z.b,k=z.c,i=1-j-k;
        #define AT(X) (a.X*i+b.X*j+c.X*k)
        float visibility=i*ao[a.id]+j*ao[b.id]+k*ao[c.id];
        Coords s{AT(p),unit(AT(n)),AT(u),AT(v),AT(arc),AT(span),visibility,AT(curve),a.mat,a.part};
        Pigment m=paint(s);
        C detail{};
        if(!relief.empty()){
            const auto& high=relief[pix];
            // Warm scumbled pigment along the anatomy. The normal channel below
            // also transfers brush cuts from the sculpt, independently of colour.
            float glaze=clamp(high.anatomy*2.7f+high.tool*5.2f,-16.f,16.f);
            m.colour=m.colour+V{1,.84f,.77f}*glaze;
            detail=colour({127.5f+high.anatomy*18,127.5f+high.tool*50,255*len2(high.n)});
        }
        height[pix]=m.relief*.001f;
        out[pix]={colour(m.colour),{},colour({m.ao*255,m.rough*255,0}),
                  colour({127+127*m.relief,127+127*s.curv,255*visibility}),detail};
    }
    // Local dP/dUV is reconstructed after packing, so rotations of charts and
    // mirrored limbs share the exact same tangent convention.
    #pragma omp parallel for schedule(static) num_threads(2)
    for(int pix=0;pix<S;pix++){
        auto z=raster[pix];if(z.fi<0)continue;
        auto& [a,b,c]=fs[z.fi];float j=z.b,k=z.c,i=1-j-k;
        V n=unit(AT(n)),t=unit(AT(t));
        t=unit(t-n*dot(t,n));V bit=cross(n,t)*(a.sign>=0?1.f:-1.f);
        float xB=b.x-a.x,yB=b.y-a.y,xC=c.x-a.x,yC=c.y-a.y;
        V pb=b.p-a.p,pc=c.p-a.p;
        auto slope=[&](int step){
            int lo=pix-step,hi=pix+step;
            auto valid=[&](int p){return p>=0&&p<S&&raster[p].fi>=0&&fs[raster[p].fi].a.mat==a.mat;};
            int l=valid(lo),r=valid(hi);
            return (height[r?hi:pix]-height[l?lo:pix])/max(1,l+r);
        };
        float sx=slope(1),sy=slope(W),rb=-(sx*xB+sy*yB),rc=-(sx*xC+sy*yC);
        float bx=dot(pb,t),by=dot(pb,bit),cx=dot(pc,t),cy=dot(pc,bit);
        float det=bx*cy-cx*by;
        V ball={0,0,1};
        if(abs(det)>1e-14f){
            ball.x=(rb*cy-rc*by)/det;
            ball.y=(rc*bx-rb*cx)/det;
            float q=sqrtf(ball.x*ball.x+ball.y*ball.y);
            ball.x/=(1+.91f*q);ball.y/=(1+.91f*q);
        }
        out[pix].toolNormal=colour((unit(ball)+gray(1))*127.5f);
        if(!relief.empty()&&len2(relief[pix].n)>.5f){
            V target=relief[pix].n;
            float w=1/max(.63f,dot(target,n));
            ball.x+=w*dot(target,t);
            ball.y+=w*dot(target,bit);
        }
        out[pix].nrm=colour((unit(ball)+gray(1))*127.5f);
        #undef AT
    }
    printf("brush %.2fs\n",sec());fflush(stdout);
    // Expand gutters through all mip levels to avoid transparent/black seams.
    vector<int> q;
    for(int y=1;y<W-1;y++)for(int x=1;x<W-1;x++){
        int id=y*W+x;
        if(raster[id].fi!=-1&&(raster[id-1].fi==-1||raster[id+1].fi==-1||
                  raster[id-W].fi==-1||raster[id+W].fi==-1))q.push_back(id);
    }
    for(size_t h=0;h<q.size();h++){
        int t=q[h],x=t%W;
        auto dilate=[&](int k){
            if(k>=0&&k<S&&raster[k].fi==-1){out[k]=out[t];raster[k].fi=-2;q.push_back(k);}
        };
        if(x>0)dilate(t-1);if(x<W-1)dilate(t+1);dilate(t-W);dilate(t+W);
    }
    vector<C> pixels(S);
    for(auto [name,slot]:{pair{"albedo",&Sample::rgb},pair{"normal",&Sample::nrm},pair{"orm",&Sample::orm},pair{"masks",&Sample::layers},pair{"detail",&Sample::detail},pair{"toolNormal",&Sample::toolNormal}}){
        if(relief.empty()&&slot==&Sample::detail)continue;
        for(int i=0;i<S;i++)pixels[i]=out[i].*slot;
        save(dir+name+".rgb",pixels);
    }
    printf("done %.2fs\n",sec());
}
