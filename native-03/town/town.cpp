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
int main(int argc, char** argv) {
    if (argc != 2) return 2;
    const auto count = static_cast<u32>(std::strtoul(argv[1], nullptr, 10));
    std::vector<u32> money(1000000,1000);
    u64 ok=0, volume=0;
    auto start=std::chrono::steady_clock::now();
    for (u32 i=0; i<count; ++i) {
        u64 v=mix(i);
        auto a=(((v & 0xffffff) * 1000000) >> 24);
        auto b=((((v >> 24) & 0xffffff) * 999999) >> 24);
        if (b >= a) ++b;
        u32 n=1+static_cast<u32>(((v >> 48)*200)>>16);
        auto from=money[a], to=money[b];
        if (n <= from && n <= UINT32_MAX-to) {
            money[a]=from-n;
            money[b]=credit(to,n);
            ++ok;
            volume+=n;
        }
    }
    auto elapsed=std::chrono::steady_clock::now()-start;
    FILE* f=nullptr;
    if(fopen_s(&f,"town_cpp.bin","wb") || fwrite(money.data(),sizeof(u32),money.size(),f)!=money.size() || fclose(f)) return 3;
    std::printf("%llu %llu %lld\n",ok,volume,std::chrono::duration_cast<std::chrono::nanoseconds>(elapsed).count());
}
