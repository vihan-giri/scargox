# Smaller workload (fib30 + 20M): full size would take ~a minute in Python
import sys
sys.setrecursionlimit(10000)
def fib(n):
    return n if n < 2 else fib(n-1)+fib(n-2)
print(fib(30))
x = 88172645463325252
acc = 0
for _ in range(20000000):
    x ^= (x << 13) & 0xFFFFFFFFFFFFFFFF
    if x >= 1 << 63: x -= 1 << 64
    x ^= x >> 17
    x ^= (x << 5) & 0xFFFFFFFFFFFFFFFF
    if x >= 1 << 63: x -= 1 << 64
    acc += x & 1023
print(acc); print(x)
