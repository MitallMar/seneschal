#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <algorithm>
#include <vector>
#include <chrono>
#include <stdexcept>
using namespace std;
using Clock=chrono::steady_clock;
struct Mat { double v[3][4]; };
struct Leg { double ax,ay,az,bx,by,bz,mx,my,mz,L,R; };
struct Result { double status,x,y,z; };
constexpr size_t N=6725;
template<class T> void io(const char* file,const char* mode,vector<T>& data) {
    FILE* f=nullptr;
    if(fopen_s(&f,file,mode)) throw runtime_error(file);
    auto n=(*mode=='r')? fread(data.data(),sizeof(T),data.size(),f)
                       : fwrite(data.data(),sizeof(T),data.size(),f);
    if(fclose(f)||n!=data.size())throw runtime_error(file);
}
__declspec(noinline) void fk(const Mat* local,Mat* out,const int* parents) {
    copy_n(local,N,out);
    for(int j=1;j<32;++j) {
        size_t p=parents[j]*N;
        for(size_t t=j*N;t<(j+1)*N;++t,++p) {
            const auto &b=local[t].v;
            for(int w=0;w<3;++w) {
                const auto &[x,y,z,q]=out[p].v[w];
                auto &c=out[t].v[w];
                c[0]=x*b[0][0]+y*b[1][0]+z*b[2][0];
                c[1]=x*b[0][1]+y*b[1][1]+z*b[2][1];
                c[2]=x*b[0][2]+y*b[1][2]+z*b[2][2];
                c[3]=x*b[0][3]+y*b[1][3]+z*b[2][3]+q;
            }
        }
    }
}
Result solve(const Leg &a) {
    const auto &[ax,ay,az,bx,by,bz,mx,my,mz,L,R]=a;
    double x=bx-ax,y=by-ay,z=bz-az;
    double d2=x*x+y*y+z*z,d=sqrt(d2);
    if(d>L+R || d<abs(L-R))return {0,0,0,0};
    if(d<1e-12)return {2,0,0,0};
    x/=d;y/=d;z/=d;
    double u=mx-ax,v=my-ay,w=mz-az;
    double s=x*u+y*v+z*w;
    u-=s*x;v-=s*y;w-=s*z;
    double h=sqrt(u*u+v*v+w*w);
    if(h<1e-12)return {2,0,0,0};
    double q=(L*L-R*R+d2)/(2*d);
    double k=sqrt(max(0.,L*L-q*q))/h;
    return {1,ax+q*x+k*u,ay+q*y+k*v,az+q*z+k*w};
}
__declspec(noinline) void ik(const vector<Leg>& in,vector<Result>& out){
    for(size_t j=0;j<in.size();j++)out[j]=solve(in[j]);
}
int main(int argc,char** argv){
    if(argc!=2)return 2;
    int reps=atoi(argv[1]);
    vector<int> parents(32);
    vector<Mat> local(32*N),world(32*N);
    vector<Leg> legs(12*N);
    vector<Result> results(legs.size());
    io("parents.bin","rb",parents);io("local.bin","rb",local);io("legs.bin","rb",legs);
    for(int j=1;j<32;j++)if(parents[j]<0||parents[j]>=j)return 3;
    fk(local.data(),world.data(),parents.data());
    auto start=Clock::now();
    for(int r=0;r<reps;r++)fk(local.data(),world.data(),parents.data());
    auto dt=Clock::now()-start;
    printf("fk %d %lld\n",reps,chrono::duration_cast<chrono::nanoseconds>(dt).count());
    ik(legs,results);
    start=Clock::now();
    for(int r=0;r<reps;r++)ik(legs,results);
    dt=Clock::now()-start;
    printf("ik %d %lld\n",reps,chrono::duration_cast<chrono::nanoseconds>(dt).count());
    io("cpp_fk.bin","wb",world);io("cpp_ik.bin","wb",results);
}
