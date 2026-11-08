"""Otsu global threshold."""
import numpy as np
from src.validation import validate


def otsu(image):
    image = validate(image)
    hist = np.bincount(image.ravel(), minlength=256).astype(float)
    weights = np.cumsum(hist)
    sums = np.cumsum(hist * np.arange(256))
    denominator = weights * (image.size - weights)
    score = np.full(256, -np.inf)
    valid = denominator > 0
    score[valid] = (sums[-1] * weights[valid] - sums[valid] * image.size)**2 / denominator[valid]
    # First maximizer; constant image yields an empty foreground mask.
    threshold = int(np.argmax(score)) if valid.any() else int(image.flat[0])
    return image > threshold, threshold
