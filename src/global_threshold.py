"""Fixed global threshold."""
import numpy as np
from src.validation import validate


def global_threshold(image, threshold=128):
    image = validate(image)
    if type(threshold) is not int or not 0 <= threshold <= 255:
        raise ValueError('threshold must be an integer in [0, 255]')
    return image > threshold, threshold
