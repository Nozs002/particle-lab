"""Triangle histogram threshold."""
import numpy as np
from src.validation import validate


def triangle(image):
    """Histogram geometry with ImageJ-style empty endpoints and one-bin shift.

    Constant images are handled explicitly. Does not apply ImageJ's generic
    bilevel shortcut; see BACKEND.md for comparison conventions.
    """
    image = validate(image)
    histogram = np.bincount(image.ravel(), minlength=256)
    occupied = np.flatnonzero(histogram)
    if len(occupied) == 1:
        return np.zeros(image.shape, bool), int(occupied[0])
    left = max(0, int(occupied[0]) - 1)
    right = min(255, int(occupied[-1]) + 1)
    peak = int(histogram.argmax())
    reverse = peak - left < right - peak
    if reverse:
        histogram = histogram[::-1]
        left, peak = 255 - right, 255 - peak
    if left == peak:
        threshold = 255 - left if reverse else left
    else:
        # Signed distances up to a common positive normalization factor.
        levels = np.arange(left, peak + 1)
        distances = histogram[peak] * (levels - left) + (left - peak) * (histogram[levels] - histogram[left])
        split = left + int(np.argmax(distances)) - 1
        threshold = 255 - split if reverse else split
    threshold = int(np.clip(threshold, 0, 255))
    return image > threshold, threshold
