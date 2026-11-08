"""Grid perimeter counting exposed pixel edges, including hole boundaries."""
import numpy as np


def perimeter(region):
    padded = np.pad(np.asarray(region, dtype=bool).astype(np.int8), 1)
    return int(np.abs(np.diff(padded, axis=0)).sum()
               + np.abs(np.diff(padded, axis=1)).sum())
