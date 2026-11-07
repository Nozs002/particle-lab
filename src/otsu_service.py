"""Image transport and validation for the Otsu API, independent of HTTP."""
import base64
import binascii
import io
import time
import warnings

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from src.algorithms import otsu

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 16_000_000


def png_data_url(array):
    stream = io.BytesIO()
    Image.fromarray(array).save(stream, format='PNG')
    return 'data:image/png;base64,' + base64.b64encode(stream.getvalue()).decode('ascii')


def analyze_otsu(payload):
    if not isinstance(payload, dict):
        raise ValueError('Nội dung yêu cầu phải là một JSON object.')
    foreground = payload.get('foreground', 'bright')
    if foreground not in ('bright', 'dark'):
        raise ValueError('foreground phải là bright hoặc dark.')
    data = payload.get('image')
    if not isinstance(data, str) or not data.startswith('data:image/') or ';base64,' not in data:
        raise ValueError('image phải là ảnh dạng data URL base64.')
    encoded = data.split(';base64,', 1)[1]
    if len(encoded) > 4 * ((MAX_FILE_BYTES + 2) // 3):
        raise ValueError('Ảnh vượt quá giới hạn 10 MB.')
    try:
        raw = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error) as error:
        raise ValueError('Dữ liệu base64 không hợp lệ.') from error
    if not raw or len(raw) > MAX_FILE_BYTES:
        raise ValueError('Ảnh rỗng hoặc vượt quá giới hạn 10 MB.')
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(raw)) as source:
                if source.format not in ('PNG', 'JPEG', 'WEBP'):
                    raise ValueError('Chỉ hỗ trợ PNG, JPEG và WEBP.')
                if source.width * source.height > MAX_PIXELS:
                    raise ValueError('Ảnh vượt quá giới hạn 16 triệu pixel.')
                if getattr(source, 'n_frames', 1) != 1:
                    raise ValueError('Chỉ hỗ trợ ảnh tĩnh một khung hình.')
                if source.mode not in ('1', 'L', 'LA', 'P', 'RGB', 'RGBA'):
                    raise ValueError('Chỉ hỗ trợ ảnh 8 bit; chưa hỗ trợ ảnh 16 bit hoặc số thực.')
                # PNG 16-bit gray can be exposed as mode I on some Pillow versions.
                if source.format == 'PNG' and raw[24] == 16:
                    raise ValueError('Chưa hỗ trợ ảnh PNG 16 bit.')
                oriented = ImageOps.exif_transpose(source)
                rgba = oriented.convert('RGBA')
                background = Image.new('RGBA', rgba.size, 'white')
                gray = np.array(Image.alpha_composite(background, rgba).convert('L'))
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError,
            Image.DecompressionBombWarning) as error:
        raise ValueError('Không đọc được ảnh hoặc ảnh vượt giới hạn an toàn.') from error
    start = time.perf_counter()
    bright_mask, threshold = otsu(gray)
    # An image without contrast has no separable objects in either polarity.
    constant = bool(gray.min() == gray.max())
    mask = bright_mask if foreground == 'bright' or constant else ~bright_mask
    elapsed_ms = (time.perf_counter() - start) * 1000
    foreground_pixels = int(mask.sum())
    return {
        'method': 'otsu', 'threshold': threshold, 'foreground': foreground,
        'width': int(gray.shape[1]), 'height': int(gray.shape[0]),
        'foreground_pixels': foreground_pixels,
        'foreground_fraction': foreground_pixels / gray.size,
        'threshold_ms': elapsed_ms,
        'histogram': np.bincount(gray.ravel(), minlength=256).tolist(),
        'mask_png': png_data_url(mask.astype(np.uint8) * 255),
        'grayscale_png': png_data_url(gray),
        'warnings': ['Ảnh đồng nhất: trả mặt nạ rỗng.'] if constant else [],
        'conventions': {
            'grayscale': 'Pillow L; alpha composited on white; EXIF orientation applied',
            'comparison': 'I > T' if foreground == 'bright' else 'I <= T',
            'tie': 'first maximum', 'constant_image': 'empty mask',
            'postprocessing': 'none',
        },
    }
