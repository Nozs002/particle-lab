"""Label foreground connected components with 4- or 8-neighbor adjacency,
and optionally separate touching particles using Distance Transform + Watershed."""
import numpy as np
from scipy import ndimage


def connected_components(mask, connectivity=8):
    if connectivity not in (4, 8):
        raise ValueError('connectivity phải là 4 hoặc 8.')
    structure = ndimage.generate_binary_structure(2, 1 if connectivity == 4 else 2)
    return ndimage.label(mask, structure)


def separate_touching_particles(mask, min_distance=5, smooth_sigma=1.0, connectivity=8):
    """Tách các hạt chạm nhau bằng distance transform và watershed có giới hạn trong mask.

    ``min_distance`` là khoảng cách tối thiểu (pixel) giữa các hạt giống;
    ``smooth_sigma`` làm trơn distance transform trước khi tìm cực đại.
    """
    mask = np.asarray(mask, dtype=bool)
    if mask.ndim != 2:
        raise ValueError('mask phải là ảnh nhị phân 2D.')
    if connectivity not in (4, 8):
        raise ValueError('connectivity phải là 4 hoặc 8.')
    if isinstance(min_distance, bool) or not isinstance(min_distance, (int, np.integer)) or min_distance < 1:
        raise ValueError('min_distance phải là số nguyên >= 1.')
    if (isinstance(smooth_sigma, bool)
            or not isinstance(smooth_sigma, (int, float, np.integer, np.floating))
            or not np.isfinite(smooth_sigma) or smooth_sigma < 0):
        raise ValueError('smooth_sigma phải là số hữu hạn >= 0.')
    if not np.any(mask):
        return np.zeros(mask.shape, dtype=np.int32), 0

    # 1. Biến đổi khoảng cách Euclid từ tiền cảnh tới biên nền
    distance = ndimage.distance_transform_edt(mask)
    if smooth_sigma > 0:
        distance = ndimage.gaussian_filter(distance, sigma=smooth_sigma)

    # 2. Tìm các đỉnh cực đại cục bộ làm hạt giống (markers) cho từng tâm hạt
    size = 2 * min_distance + 1
    local_max = (distance == ndimage.maximum_filter(distance, size=size)) & mask
    structure = ndimage.generate_binary_structure(2, 1 if connectivity == 4 else 2)
    markers, num_markers = ndimage.label(local_max, structure=structure)

    if num_markers <= 1:
        return connected_components(mask, connectivity=connectivity)

    # 3. Đảo distance để tâm hạt là đáy. scipy watershed_ift không có tham số
    # mask, nên đặt nền thành hàng rào cao hơn mọi pixel tiền cảnh. Nhờ vậy các
    # marker cạnh tranh bên trong mask trước khi quá trình lan ra vùng nền.
    dist_norm = distance.max() - distance
    surface = np.full(mask.shape, 255, dtype=np.uint8)
    if dist_norm.max() > 0:
        surface[mask] = np.clip((dist_norm[mask] / dist_norm.max()) * 254, 0, 254).astype(np.uint8)
    else:
        surface[mask] = 0

    labels = ndimage.watershed_ift(surface, markers.astype(np.int32), structure=structure)

    # Chỉ trả nhãn cho tiền cảnh gốc.
    labels = np.where(mask, labels, 0)
    num_features = int(labels.max())
    return labels, num_features
