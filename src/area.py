"""Object area in pixels; excludes background and holes."""
import numpy as np


def area(region):
    return int(np.count_nonzero(region))
