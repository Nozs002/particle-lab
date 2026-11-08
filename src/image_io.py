"""Shared decoding for previews and analysis; thresholds always receive uint8."""
import base64
import binascii
import io
import warnings

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 16_000_000


def decode_image(payload):
    if not isinstance(payload, dict):
        raise ValueError('Nội dung yêu cầu phải là JSON object.')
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
    page = payload.get('page', 0)
    if type(page) is not int or page < 0:
        raise ValueError('page phải là số nguyên không âm, bắt đầu từ 0.')
    notices = []
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(raw)) as source:
                fmt = source.format
                if fmt not in ('PNG', 'JPEG', 'WEBP', 'TIFF'):
                    raise ValueError('Chỉ hỗ trợ PNG, JPEG, WEBP và TIFF.')
                pages = getattr(source, 'n_frames', 1)
                if fmt != 'TIFF' and pages != 1:
                    raise ValueError('Chỉ hỗ trợ ảnh động/nhiều trang ở định dạng TIFF.')
                if page >= pages:
                    raise ValueError(f'Trang ảnh không tồn tại. Ảnh có {pages} trang.')
                source.seek(page)
                if source.width * source.height > MAX_PIXELS:
                    raise ValueError('Trang ảnh vượt quá giới hạn 16 triệu pixel.')
                mode = source.mode
                bits = source.tag_v2.get(258, (8,)) if fmt == 'TIFF' else (8,)
                if isinstance(bits, int):
                    bits = (bits,)
                unsigned16 = fmt == 'TIFF' and len(bits) == 1 and bits[0] == 16 and (mode.startswith('I;16') or mode == 'I')
                if unsigned16:
                    sample_format = source.tag_v2.get(339, (1,))
                    if isinstance(sample_format, int):
                        sample_format = (sample_format,)
                    unsigned16 = all(value == 1 for value in sample_format)
                if fmt == 'TIFF' and any(bit > 8 for bit in bits) and not unsigned16:
                    raise ValueError('TIFF độ sâu cao hiện chỉ hỗ trợ ảnh xám unsigned 16 bit; chưa hỗ trợ float, signed hoặc RGB 16 bit.')
                if mode not in ('1', 'L', 'LA', 'P', 'RGB', 'RGBA') and not unsigned16:
                    raise ValueError('Chỉ hỗ trợ ảnh 8 bit hoặc TIFF xám unsigned 16 bit.')
                if fmt == 'PNG' and raw[24] == 16:
                    raise ValueError('Chưa hỗ trợ ảnh PNG 16 bit.')
                oriented = ImageOps.exif_transpose(source)
                conversion = 'Pillow L; alpha composited on white; EXIF orientation applied'
                scaling = None
                if unsigned16:
                    values = np.array(oriented).astype(np.float64)
                    low, high = float(values.min()), float(values.max())
                    gray = np.rint((values-low) * (255.0/(high-low))).astype(np.uint8) if high > low else np.zeros(values.shape, np.uint8)
                    scaling = {'source_min': low, 'source_max': high, 'target_min': 0, 'target_max': 255}
                    conversion = 'uint16 grayscale; per-page min-max to uint8; nearest rounding; constant maps to zero'
                    notices.append('TIFF 16 bit được quy đổi min–max từng trang về 0–255. Ngưỡng hiển thị ở thang 8 bit.')
                else:
                    rgba = oriented.convert('RGBA')
                    gray = np.array(Image.alpha_composite(Image.new('RGBA', rgba.size, 'white'), rgba).convert('L'))
                if pages > 1:
                    notices.append(f'Đang xử lý trang {page+1}/{pages}; không gộp các trang thành ảnh 3D.')
                info = dict(format=fmt, source_mode=mode, source_bits=16 if unsigned16 else (1 if mode == '1' else 8),
                            page=page, page_count=pages, conversion=conversion, scaling=scaling)
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError,
            Image.DecompressionBombWarning) as error:
        raise ValueError('Không đọc được ảnh hoặc ảnh vượt giới hạn an toàn.') from error
    return gray, info, notices
