"""Maximum Feret diameter from the convex hull of pixel corners."""
import numpy as np
from scipy import ndimage
from scipy.spatial import ConvexHull


def feret_diameter(region):
    """Maximum distance on the convex hull of outer pixel corners.

    Pixel squares have unit sides, so a single pixel has Feret sqrt(2).
    Hull construction O(b log b), rotating calipers O(h).
    """
    boundary = region & ~ndimage.binary_erosion(region)
    y, x = np.nonzero(boundary)
    corners = np.concatenate([np.column_stack((x + dx, y + dy))
                              for dx, dy in ((0, 0), (1, 0), (1, 1), (0, 1))])
    points = np.unique(corners, axis=0)
    vertices = points[ConvexHull(points).vertices].astype(float)
    h = len(vertices)
    j = 1
    best = 0.0
    for i in range(h):
        edge = vertices[(i + 1) % h] - vertices[i]
        def area(k):
            offset = vertices[k % h] - vertices[i]
            return abs(edge[0] * offset[1] - edge[1] * offset[0])
        for _ in range(h):
            if area(j + 1) <= area(j):
                break
            j = (j + 1) % h
        for a in (i, (i + 1) % h):
            delta = vertices[a] - vertices[j]
            best = max(best, float(delta @ delta))
    return float(np.sqrt(best))
