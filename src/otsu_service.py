"""Image transport and validation for the Otsu API, independent of HTTP."""
import base64
import io
import time

import numpy as np
from PIL import Image

from src.otsu import otsu
from src.global_threshold import global_threshold
from src.triangle_threshold import triangle
from src.local_threshold import sauvola
from src.molim import molim
from src.dilim import dilim
from src.particle_analysis import analyze_particles

from src.image_io import decode_image, MAX_FILE_BYTES, MAX_PIXELS
METHODS = ('global', 'otsu', 'triangle', 'sauvola', 'molim', 'dilim')


def number(value, name, low, high, integer=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f'{name} phải là số hữu hạn.')
    if not low <= value <= high or not np.isfinite(value) or integer and int(value) != value:
        raise ValueError(f'{name} phải nằm trong [{low}, {high}]' + (' và là số nguyên.' if integer else '.'))
    return int(value) if integer else float(value)


def analyze_image(payload):
    if not isinstance(payload, dict):
        raise ValueError('Nội dung yêu cầu phải là một JSON object.')
    method = payload.get('method', 'otsu')
    if not isinstance(method, str) or method not in METHODS:
        raise ValueError('Phương pháp không được hỗ trợ.')
    params = payload.get('parameters', {})
    if not isinstance(params, dict):
        raise ValueError('parameters phải là JSON object.')
    for key in ('force', 'analyze_particles', 'exclude_edges'):
        value = params.get(key, False) if key == 'force' else payload.get(key, False)
        if type(value) is not bool:
            raise ValueError(f'{key} phải là boolean.')
    return _analyze(payload, method, params)


def png_data_url(array):
    stream = io.BytesIO()
    Image.fromarray(array).save(stream, format='PNG')
    return 'data:image/png;base64,' + base64.b64encode(stream.getvalue()).decode('ascii')


def analyze_otsu(payload):
    if not isinstance(payload, dict):
        raise ValueError('Nội dung yêu cầu phải là một JSON object.')
    return analyze_image({**payload, 'method': 'otsu'})


def _analyze(payload, method, params):
    if not isinstance(payload, dict):
        raise ValueError('Nội dung yêu cầu phải là một JSON object.')
    foreground = payload.get('foreground', 'bright')
    if not isinstance(foreground, str) or foreground not in ('bright', 'dark'):
        raise ValueError('foreground phải là bright hoặc dark.')
    gray, image_info, input_warnings = decode_image(payload)
    if (method == 'sauvola' or payload.get('analyze_particles', False)) and gray.size > 4_000_000:
        raise ValueError('Local threshold và phân tích hạt giới hạn 4 triệu pixel; hãy dùng ảnh nhỏ hơn.')
    threshold_metadata = {}
    if method == 'global':
        params = {'threshold': number(params.get('threshold', 128), 'threshold', 0, 255, True)}
    elif method == 'sauvola':
        window = number(params.get('window', 31), 'window', 3, 101, True)
        if window % 2 == 0:
            raise ValueError('window phải là số lẻ.')
        params = {'radius': window // 2, 'k': number(params.get('k', .2), 'k', 0, 1),
                  'dynamic_range': number(params.get('r', 128), 'r', 1, 255)}
    elif method in ('molim', 'dilim'):
        params = {'force': params.get('force', False)}
    else:
        params = {}
    start = time.perf_counter()
    # An image without contrast has no separable objects in either polarity.
    constant = bool(gray.min() == gray.max())
    if constant and method != 'global':
        bright_mask, threshold = np.zeros(gray.shape, bool), int(gray.flat[0])
        if method == 'sauvola':
            value = 255-threshold if foreground == 'dark' else threshold
            threshold = np.full(gray.shape, value, dtype=float)
    elif method in ('molim', 'dilim'):
        bright_mask, threshold, threshold_metadata = {'molim': molim, 'dilim': dilim}[method](gray, **params)
    elif method == 'sauvola':
        # Normalize dark objects to bright before local statistics.
        working = 255-gray if foreground == 'dark' else gray
        bright_mask, threshold = sauvola(working, **params)
    else:
        bright_mask, threshold = {'otsu': otsu, 'global': global_threshold, 'triangle': triangle}[method](gray, **params)
    mask = bright_mask if foreground == 'bright' or method == 'sauvola' or constant and method != 'global' else ~bright_mask
    elapsed_ms = (time.perf_counter() - start) * 1000
    foreground_pixels = int(mask.sum())
    threshold_summary = None
    if isinstance(threshold, np.ndarray):
        threshold_summary = dict(min=float(threshold.min()), max=float(threshold.max()), mean=float(threshold.mean()))
        threshold = None
    response = {
        'method': method, 'threshold': threshold, 'foreground': foreground,
        'threshold_summary': threshold_summary, 'parameters': params,
        'threshold_metadata': threshold_metadata, 'image_info': image_info,
        'width': int(gray.shape[1]), 'height': int(gray.shape[0]),
        'foreground_pixels': foreground_pixels,
        'foreground_fraction': foreground_pixels / gray.size,
        'threshold_ms': elapsed_ms,
        'histogram': np.bincount(gray.ravel(), minlength=256).tolist(),
        'mask_png': png_data_url(mask.astype(np.uint8) * 255),
        'grayscale_png': png_data_url(gray),
        'warnings': input_warnings + (['Ảnh đồng nhất: trả mặt nạ rỗng.'] if constant and method != 'global' else []),
        'conventions': {
            'grayscale': image_info['conversion'],
            'comparison': '255-I > T(x,y)' if method == 'sauvola' and foreground == 'dark' else 'I > T' if foreground == 'bright' else 'I <= T',
            'tie': 'first maximum', 'constant_image': 'fixed threshold for global; empty mask for automatic methods',
            'postprocessing': 'none',
        },
    }
    if method in ('molim', 'dilim'):
        response['warnings'].append('Limited mean giả thiết đối tượng chiếm dưới 50% diện tích. Chưa đối chiếu end-to-end với Fiji.')
    if payload.get('analyze_particles', False):
        connectivity = number(payload.get('connectivity', 8), 'connectivity', 4, 8, True)
        if connectivity not in (4, 8):
            raise ValueError('connectivity phải là 4 hoặc 8.')
        min_area = number(payload.get('min_area', 20), 'min_area', 1, MAX_PIXELS, True)
        measurements = payload.get('measurements', ['area', 'perimeter', 'circularity', 'feret'])
        allowed = ('area', 'perimeter', 'circularity', 'feret')
        if not isinstance(measurements, list) or not measurements or any(not isinstance(m, str) or m not in allowed for m in measurements):
            raise ValueError('Chọn ít nhất một phép đo hợp lệ.')
        started = time.perf_counter()
        labels, rows, raw_count = analyze_particles(mask, connectivity, min_area,
                                                   payload.get('exclude_edges', False), measurements)
        response['analysis_ms'] = (time.perf_counter() - started) * 1000
        colors = np.zeros((len(rows)+1, 3), np.uint8)
        for index in range(1, len(rows)+1):
            colors[index] = (60 + index*73 % 196, 60 + index*113 % 196, 60 + index*157 % 196)
        response.update(particles=rows, object_count=len(rows), raw_object_count=raw_count,
                        labels_png=png_data_url(colors[labels]),
                        filtered_mask_png=png_data_url((labels > 0).astype(np.uint8)*255),
                        analysis_parameters=dict(connectivity=connectivity, min_area=min_area,
                                                 exclude_edges=payload.get('exclude_edges', False), measurements=measurements))
        response['conventions'].update(perimeter='exposed pixel edges, including holes',
                                       feret='convex hull of pixel corners; maximum Euclidean diameter')
    return response


def preview_image(payload):
    gray, info, notices = decode_image(payload)
    return dict(preview_png=png_data_url(gray), width=int(gray.shape[1]), height=int(gray.shape[0]), image_info=info, warnings=notices)
