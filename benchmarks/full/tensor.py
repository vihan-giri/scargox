import numpy as np
n = 25_000_000
w = np.full(n, 0.01, dtype=np.float32)
g = np.full(n, 0.001, dtype=np.float32)
m = np.zeros(n, dtype=np.float32)
v = np.zeros(n, dtype=np.float32)
for _ in range(3):
    m = 0.9 * m + 0.1 * g
    v = 0.999 * v + 0.001 * g * g
    w = w - 0.001 * m / (np.sqrt(v) + 1e-8)
print(float(w.astype(np.float64).sum()))
