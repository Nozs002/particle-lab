"""Local threshold using Sauvola, square windows and replicated borders."""
import numpy as np
from src.validation import validate


def box_mean(image, radius):
    if not isinstance(radius, int) or radius < 1:
        raise ValueError('radius must be a positive integer')
    width = 2 * radius + 1
    padded = np.pad(np.asarray(image, dtype=float), radius, mode='edge')
    integral = np.pad(padded, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    return (integral[width:, width:] - integral[:-width, width:]
            - integral[width:, :-width] + integral[:-width, :-width]) / width**2


def sauvola(image, radius=15, k=0.2, dynamic_range=128.0):
    image = validate(image).astype(float)
    if not np.isfinite(k) or not np.isfinite(dynamic_range) or dynamic_range <= 0:
        raise ValueError('k must be finite and dynamic_range positive')
    mean = box_mean(image, radius)
    std = np.sqrt(np.maximum(box_mean(image**2, radius) - mean**2, 0))
    threshold = mean * (1 + k * (std / dynamic_range - 1))
    return image > threshold, threshold
