"""Pixel metrics and one-to-one object matching for experiments."""
import numpy as np
from scipy.optimize import linear_sum_assignment


def evaluate(prediction, truth, iou_threshold=0.5):
    """One-to-one maximum-cardinality matching above a fixed IoU threshold."""
    if prediction.shape != truth.shape or not 0 < iou_threshold <= 1:
        raise ValueError('Shapes must match and IoU threshold must be in (0, 1]')
    p, t = prediction > 0, truth > 0
    intersection = np.count_nonzero(p & t)
    union = np.count_nonzero(p | t)
    total = p.sum() + t.sum()
    # Labels are remapped so noncontiguous IDs are supported.
    pred_ids = np.unique(prediction[p])
    true_ids = np.unique(truth[t])
    n, m = len(pred_ids), len(true_ids)
    overlap = np.zeros((n, m))
    if n and m:
        pred_areas = np.bincount(
            np.searchsorted(pred_ids, prediction[p]), minlength=n
        )
        true_areas = np.bincount(
            np.searchsorted(true_ids, truth[t]), minlength=m
        )
        intersecting = p & t
        pred_codes = np.searchsorted(pred_ids, prediction[intersecting])
        true_codes = np.searchsorted(true_ids, truth[intersecting])
        intersections = np.bincount(
            pred_codes * m + true_codes, minlength=n * m
        ).reshape(n, m)
        unions = pred_areas[:, None] + true_areas[None, :] - intersections
        np.divide(intersections, unions, out=overlap, where=unions > 0)
    accepted = overlap >= iou_threshold
    ri, ci = linear_sum_assignment(accepted.astype(int), maximize=True)
    matches = int(accepted[ri, ci].sum())
    return dict(iou=float(intersection/union) if union else 1.0,
                dice=float(2*intersection/total) if total else 1.0,
                predicted_count=n, true_count=m, count_absolute_error=abs(n-m),
                object_precision=matches/n if n else float(m == 0),
                object_recall=matches/m if m else float(n == 0),
                object_f1=2*matches/(n+m) if n+m else 1.0)
