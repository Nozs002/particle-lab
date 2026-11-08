"""Differential-Limited Mean (DiLiM).

Histogram rules: Jan Brocher / BioVoxxel, Limited_Mean.java.
Citation: J. Brocher, Int. J. Image Process. 8(2), 2014, pp. 30-48.
Retained source notices and modifications: THIRD_PARTY_NOTICES.md.
"""
import numpy as np
from src.molim import _prepare_histogram, _apply_limit


def dilim(image, force=False):
    image, histogram, inverted, effective_force = _prepare_histogram(image, force)
    mode = int(histogram.argmax())
    mean = float(histogram @ np.arange(256) / histogram.sum())
    eligible = np.flatnonzero(histogram.cumsum() <= int(histogram.sum()) // 2)
    median = int(eligible[-1]) if eligible.size else 0
    median = median + 1 if median else 0
    if mode == 0 and median == 0:
        histogram[0] = 0
        if histogram.sum() == 0:
            raise ValueError('Histogram sau giới hạn rỗng; không xác định được ngưỡng limited mean.')
        limit = int(histogram @ np.arange(256) / histogram.sum())
        rule = 'intermediate_mean'
    elif mode == 0 and median > 0 or abs(median-mode) < abs(mean-median):
        limit, rule = median, 'median'
    else:
        limit, rule = mode, 'mode'
    return _apply_limit(image, histogram, limit, rule, inverted, effective_force)
