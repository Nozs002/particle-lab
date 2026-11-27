"""Particle filtering, counting and orchestration of geometric measurements."""
import numpy as np
from scipy import ndimage
from src.connected_components import connected_components, separate_touching_particles
from src.area import area as measure_area
from src.perimeter import perimeter as measure_perimeter
from src.circularity import circularity as measure_circularity
from src.feret_diameter import feret_diameter


def analyze_particles(mask, connectivity=8, min_area=20, exclude_edges=False,
                      measurements=('area', 'perimeter', 'circularity', 'feret'), max_objects=2000,
                      separate_touching=False, min_distance=5, smooth_sigma=1.0):
    if separate_touching:
        labels, count = separate_touching_particles(
            mask, min_distance=min_distance, smooth_sigma=smooth_sigma,
            connectivity=connectivity)
    else:
        labels, count = connected_components(mask, connectivity)
    areas = np.bincount(labels.ravel())
    keep = areas >= min_area
    keep[0] = False
    if exclude_edges:
        edges = np.unique(np.concatenate((labels[0], labels[-1], labels[:, 0], labels[:, -1])))
        keep[edges] = False
    if max_objects is not None and int(keep.sum()) > max_objects:
        raise ValueError(f'Quá {max_objects} đối tượng sau lọc. Tăng diện tích tối thiểu hoặc dùng ảnh nhỏ hơn.')
    remap = np.zeros(len(keep), dtype=np.int32)
    remap[keep] = np.arange(1, int(keep.sum()) + 1)
    labels = remap[labels]
    rows = []
    for index, slices in enumerate(ndimage.find_objects(labels), 1):
        region = labels[slices] == index
        y, x = np.nonzero(region)
        area = measure_area(region)
        row = dict(label=index, centroid_x=float(x.mean() + slices[1].start),
                   centroid_y=float(y.mean() + slices[0].start))
        if 'area' in measurements:
            row['area_px'] = area
        if 'perimeter' in measurements or 'circularity' in measurements:
            perimeter = measure_perimeter(region)
            if 'perimeter' in measurements:
                row['perimeter_grid_px'] = perimeter
            if 'circularity' in measurements:
                row['circularity_grid'] = measure_circularity(area, perimeter)
        if 'feret' in measurements:
            row['feret_px'] = feret_diameter(region)
        rows.append(row)
    return labels, rows, count


def particles(mask, min_area=1):
    """Legacy experiment interface: 8-connected, no edge exclusion or Feret."""
    if min_area < 1:
        raise ValueError('min_area must be >= 1')
    labels, measured, _ = analyze_particles(
        mask, connectivity=8, min_area=min_area, exclude_edges=False,
        measurements=('area', 'perimeter', 'circularity'), max_objects=None)
    # Preserve the historical field order for CSV experiment outputs.
    keys = ('label', 'area_px', 'perimeter_grid_px', 'circularity_grid',
            'centroid_x', 'centroid_y')
    return labels, [{key: row[key] for key in keys} for row in measured]
