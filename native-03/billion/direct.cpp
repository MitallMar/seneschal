#include <cstdint>
#include <cstdio>
#include <cstdlib>
using u32 = std::uint32_t;
struct Result { u32 left, right; bool ok; };
u32 credit(u32 balance, u32 amount) { return balance + amount; }
Result transfer(u32 a, u32 b, u32 n) {
    if (n > a || n > UINT32_MAX - b) return {a, b, false};
    return {a - n, credit(b, n), true};
}
u32 next(u32 x) { return x * 1664525u + 1013904223u; }
int main(int argc, char** argv) {
    if (argc != 2) return 2;
    const auto count = static_cast<u32>(std::strtoul(argv[1], nullptr, 10));
    u32 x = 42;
    std::uint64_t left = 0, right = 0, successes = 0;
    for (u32 i = 0; i < count; ++i) {
        const u32 a = next(x);
        const u32 b = x * 389569705u + 1196435762u;
        x = x * 2940799637u + 3519870697u;
        const auto [l, r, ok] = transfer(a, b, x);
        left += l;
        right += r;
        successes += ok;
    }
    std::printf("%llu %llu %llu %u\n", successes, left, right, x);
}
