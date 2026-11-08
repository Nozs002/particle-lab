"""Shared validation for nonempty 2D uint8 input images."""
import numpy as np


def validate(image):
    image = np.asarray(image)
    if image.ndim != 2 or image.size == 0 or image.dtype != np.uint8:
        raise ValueError('Expected a nonempty 2D uint8 image')
    return image
