import numpy as np
w = np.full(1_000_000, 0.5, dtype=np.float32)
g = np.full(1_000_000, 0.001, dtype=np.float32)
m = np.zeros(1_000_000, dtype=np.float32)
v = np.zeros(1_000_000, dtype=np.float32)
m = 0.9 * m + 0.1 * g
v = 0.999 * v + 0.001 * g * g
w = w - 0.001 * m / (np.sqrt(v) + 1e-8)
print(w.sum(), np.dot(w, g))
