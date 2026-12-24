#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <vector>
using u64=std::uint64_t;
using u32=std::uint32_t;
u32 credit(u32 balance, u32 amount) { return balance + amount; }
u64 mix(u64 i) {
    u64 z = (i + 1) * 0x9e3779b97f4a7c15ULL + 42;
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}
#include <thread>
#include <atomic>
#include <barrier>
#include <algorithm>
#include <utility>
using namespace std;
constexpr size_t B=32768;
struct Person { atomic<u32> money{1000}; u32 fields[63]; };
static_assert(sizeof(Person)==256);
struct City {
    vector<Person> people;
    vector<atomic<u64>> tasks;
    barrier<> gate;
    City(size_t threads):people(1000000),tasks(B),gate(threads) {
        for(u32 i=0;i<1000000;i++) for(auto& x:people[i].fields) x=i;
    }
};
u64 event(size_t i) {
    u64 v=mix(i);
    auto a=((v&0xffffff)*1000000)>>24;
    auto b=(((v>>24)&0xffffff)*999999)>>24;
    if(b>=a) ++b;
    auto n=1+(((v>>48)*200)>>16);
    return a|(b<<20)|(n<<40);
}
u64 perform(vector<Person>& p,u64 t) {
    auto a=t&0xfffff,b=(t>>20)&0xfffff;
    u32 n=static_cast<u32>(t>>40);
    u32 from=p[a].money.load(memory_order_relaxed),to=p[b].money.load(memory_order_relaxed);
    if(n>from || n>UINT32_MAX-to) return 0;
    p[a].money.store(from-n,memory_order_relaxed);
    p[b].money.store(credit(to,n),memory_order_relaxed);
    return (1ULL<<32)+n;
}
using Totals=pair<u64,u64>;
Totals worker(City& c,size_t count,size_t threads,size_t id) {
    u64 ok=0,volume=0;
    auto add=[&](u64 t){auto r=perform(c.people,t);ok+=r>>32;volume+=r&0xffffffff;};
    if(threads==1) {
        for(size_t i=0;i<count;++i) add(event(i));
        return {ok,volume};
    }
    vector<u32> seen(id==0?1000000:0,0);
    vector<u64> late;
    late.reserve(B);
    for(size_t base=0;base<count;base+=B){
        size_t len=min(count-base,B);
        if(id==0){
            auto tag=static_cast<u32>(base/B+1);
            late.clear();
            for(size_t j=0;j<len;++j){
                auto t=event(base+j);
                auto a=t&0xfffff,b=(t>>20)&0xfffff;
                bool conflict=seen[a]==tag || seen[b]==tag;
                seen[a]=tag;
                seen[b]=tag;
                if(conflict) late.push_back(t);
                c.tasks[j].store(conflict?0:t,memory_order_relaxed);
            }
        }
        c.gate.arrive_and_wait();
        for(size_t j=len*id/threads;j<len*(id+1)/threads;++j){
            auto t=c.tasks[j].load(memory_order_relaxed);
            if(t) add(t);
        }
        c.gate.arrive_and_wait();
        if(id==0) for(auto t:late) add(t);
    }
    return {ok,volume};
}
int main(int argc,char** argv){
    if(argc!=3) return 2;
    size_t count=strtoull(argv[1],nullptr,10), threads=strtoull(argv[2],nullptr,10);
    if(count>1000000000||threads<1||threads>16)return 2;
    City city(threads);
    vector<thread> jobs;
    vector<Totals> result(threads);
    auto start=chrono::steady_clock::now();
    for(size_t i=1;i<threads;i++)jobs.emplace_back([&,i]{result[i]=worker(city,count,threads,i);});
    auto [ok,volume]=worker(city,count,threads,0);
    for(auto& j:jobs)j.join();
    for(size_t i=1;i<threads;i++){ok+=result[i].first;volume+=result[i].second;}
    auto elapsed=chrono::steady_clock::now()-start;
    vector<u32> data;
    data.reserve(1000000);
    for(u32 i=0;i<1000000;++i){
        if(city.people[i].fields[62]!=i)return 4;
        data.push_back(city.people[i].money.load(memory_order_relaxed));
    }
    FILE* f=nullptr;
    if(fopen_s(&f,"city_cpp.bin","wb") || fwrite(data.data(),4,data.size(),f)!=data.size() || fclose(f))return 3;
    printf("%llu %llu %lld\n",ok,volume,chrono::duration_cast<chrono::nanoseconds>(elapsed).count());
}
