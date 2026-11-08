# Cấu trúc mã thuật toán

Mỗi nội dung trong phạm vi dự án có một module riêng:

| STT | Nội dung | File | Hàm chính |
|---|---|---|---|
| 1 | Global threshold | `global_threshold.py` | `global_threshold` |
| 2 | Otsu | `otsu.py` | `otsu` |
| 3 | Triangle threshold | `triangle_threshold.py` | `triangle` |
| 4 | Local threshold (Sauvola) | `local_threshold.py` | `sauvola` |
| 5 | MoLiM | `molim.py` | `molim` |
| 6 | DiLiM | `dilim.py` | `dilim` |
| 7 | Connected components | `connected_components.py` | `connected_components` |
| 8 | Particle analysis | `particle_analysis.py` | `analyze_particles` |
| 9 | Area | `area.py` | `area` |
| 10 | Perimeter | `perimeter.py` | `perimeter` |
| 11 | Circularity | `circularity.py` | `circularity` |
| 12 | Feret diameter | `feret_diameter.py` | `feret_diameter` |

`particle_analysis.py` gọi các module gán nhãn và đo hình học, sau đó lọc, tổng hợp bảng kết quả. `molim.py` cung cấp hàm thống kê/áp dụng giới hạn dùng chung với `dilim.py`; nhánh lựa chọn giới hạn của mỗi phương pháp nằm trong file tương ứng.

Các file hỗ trợ ngoài 12 module: `validation.py` kiểm tra ảnh, `image_io.py` đọc và quy đổi ảnh, `otsu_service.py` điều phối API, `evaluation.py` tính metric thực nghiệm. `algorithms.py` và `limited_mean.py` chỉ cung cấp import/hàm chuyển tiếp cho caller cũ, không giữ bản sao thuật toán. Hàm `particles` giữ giao diện và thứ tự cột CSV của thí nghiệm ban đầu.

Ví dụ import từ thư mục gốc dự án:

```python
from src.otsu import otsu
from src.dilim import dilim
from src.particle_analysis import analyze_particles
from src.feret_diameter import feret_diameter
```

Khởi động web vẫn bằng `python server.py` tại thư mục gốc. Việc tách file không đổi quy ước thuật toán hoặc định dạng phản hồi API. Thông tin nguồn và bản quyền MoLiM/DiLiM tại `THIRD_PARTY_NOTICES.md` ở thư mục gốc.
