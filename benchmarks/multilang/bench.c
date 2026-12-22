#include <stdio.h>
#include <stdint.h>
static int64_t fib(int64_t n) {
    if (n < 2) return n;
    return fib(n - 1) + fib(n - 2);
}
int main(void) {
    printf("%lld\n", (long long)fib(38));
    int64_t x = 88172645463325252LL;
    int64_t acc = 0;
    for (int64_t i = 0; i < 300000000; i++) {
        x ^= x << 13;
        x ^= x >> 17;
        x ^= x << 5;
        acc += x & 1023;
    }
    printf("%lld\n%lld\n", (long long)acc, (long long)x);
    return 0;
}
