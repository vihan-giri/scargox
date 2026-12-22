import numpy as np
values = np.full(25_000_000, 1.5, dtype=np.float64)
print(float(values.sum()))
