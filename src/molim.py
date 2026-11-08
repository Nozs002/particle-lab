"""Mode-Limited Mean (MoLiM).

Histogram rules: Jan Brocher / BioVoxxel, Limited_Mean.java.
Citation: J. Brocher, Int. J. Image Process. 8(2), 2014, pp. 30-48.
Retained source notices and modifications: THIRD_PARTY_NOTICES.md.
"""
import numpy as np
from src.validation import validate


def _prepare_histogram(image, force):
    image = validate(image)
    histogram = np.bincount(image.ravel(), minlength=256).astype(np.float64)
    levels = np.arange(256)
    mode = int(histogram.argmax())
    mean = float(histogram @ levels / histogram.sum())
    effective_force = force and mode not in (0, 255)
    inverted = (mode > mean) != effective_force
    if inverted:
        histogram = histogram[::-1].copy()
    return image, histogram, bool(inverted), bool(effective_force)


def _apply_limit(image, histogram, limit, rule, inverted, effective_force):
    histogram[:limit+1] = 0
    if histogram.sum() == 0:
        raise ValueError('Histogram sau giới hạn rỗng; thử phương pháp hoặc cấu hình khác.')
    internal_threshold = int(histogram @ np.arange(256) / histogram.sum())
    threshold = 254 - internal_threshold if inverted else internal_threshold
    return image > threshold, threshold, {
        'limit_rule': rule, 'limit_working': limit,
        'inverted_histogram': inverted, 'threshold_working': internal_threshold,
        'effective_force': effective_force,
    }


def molim(image, force=False):
    image, histogram, inverted, effective_force = _prepare_histogram(image, force)
    limit = int(histogram.argmax())
    return _apply_limit(image, histogram, limit, 'mode', inverted, effective_force)
