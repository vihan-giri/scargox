# Same algorithms, smaller size (Python is interpreted; sizes noted in results)
import sys
sys.setrecursionlimit(10000)
def fib(n):
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)
print(fib(30))
x = 88172645463325252
acc = 0
MASK = (1 << 64) - 1
for _ in range(20_000_000):
    x ^= (x << 13) & MASK
    x ^= x >> 17
    x ^= (x << 5) & MASK
    # emulate signed i64 overflow like C/Rust release
    if x >= (1 << 63):
        x -= (1 << 64)
    acc += x & 1023
print(acc)
print(x)
