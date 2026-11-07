"""Self-implemented thresholds for 2D uint8 images; bright foreground.

Sauvola uses square windows, edge replication and population variance.
These conventions must be checked before comparing with Fiji.
"""
import numpy as np
from scipy import ndimage
from scipy.optimize import linear_sum_assignment


def validate(image):
    image = np.asarray(image)
    if image.ndim != 2 or image.size == 0 or image.dtype != np.uint8:
        raise ValueError('Expected a nonempty 2D uint8 image')
    return image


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


def particles(mask, min_area=1):
    """8-connected objects, retaining border objects; no watershed.

    Perimeter counts exposed pixel edges (not ImageJ contour perimeter).
    Circularity can differ substantially from Fiji, especially for small objects.
    """
    if min_area < 1:
        raise ValueError('min_area must be >= 1')
    labels, count = ndimage.label(mask, structure=np.ones((3, 3)))
    areas = np.bincount(labels.ravel())
    keep = areas >= min_area
    keep[0] = False
    labels, count = ndimage.label(keep[labels], structure=np.ones((3, 3)))
    rows = []
    for index, slices in enumerate(ndimage.find_objects(labels), start=1):
        region = labels[slices] == index
        padded = np.pad(region.astype(int), 1)
        perimeter = int(np.abs(np.diff(padded, axis=0)).sum()
                        + np.abs(np.diff(padded, axis=1)).sum())
        y, x = np.nonzero(region)
        area = int(region.sum())
        rows.append(dict(label=index, area_px=area, perimeter_grid_px=perimeter,
                         circularity_grid=float(4*np.pi*area/perimeter**2),
                         centroid_x=float(x.mean()+slices[1].start),
                         centroid_y=float(y.mean()+slices[0].start)))
    return labels, rows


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
    overlap = np.zeros((len(pred_ids), len(true_ids)))
    for i, pi in enumerate(pred_ids):
        a = prediction == pi
        for j, ti in enumerate(true_ids):
            b = truth == ti
            overlap[i, j] = np.count_nonzero(a & b) / np.count_nonzero(a | b)
    accepted = overlap >= iou_threshold
    ri, ci = linear_sum_assignment(accepted.astype(int), maximize=True)
    matches = int(accepted[ri, ci].sum())
    n, m = len(pred_ids), len(true_ids)
    return dict(iou=float(intersection/union) if union else 1.0,
                dice=float(2*intersection/total) if total else 1.0,
                predicted_count=n, true_count=m, count_absolute_error=abs(n-m),
                object_precision=matches/n if n else float(m == 0),
                object_recall=matches/m if m else float(n == 0),
                object_f1=2*matches/(n+m) if n+m else 1.0)
