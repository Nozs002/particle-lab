# Backend Otsu

Chạy từ thư mục gốc với Python và dependency trong `requirements.txt`:

```powershell
python -m pip install -r requirements.txt
python server.py
```

Mở [Particle Lab](http://127.0.0.1:8080), tải ảnh hoặc dùng ảnh mẫu, chọn Otsu rồi nhấn **Chạy Otsu**. Máy chủ phục vụ cả giao diện và API trên cùng origin, chỉ lắng nghe địa chỉ loopback. Đổi cổng bằng `python server.py --port 8081`. Không cần framework hoặc dependency mới ngoài bộ thư viện hiện tại. Đây là máy chủ phát triển cục bộ, chưa phải cấu hình triển khai production.

## API

`GET /api/health` trả `{"status":"ok","methods":["otsu"]}`.

`POST /api/otsu`, Content-Type `application/json`:

```json
{
  "image": "data:image/png;base64,...",
  "foreground": "bright"
}
```

`foreground` là `bright` (mặc định) hoặc `dark`. Ảnh PNG, JPEG, WEBP tĩnh tối đa 10 MB, tối đa 16 triệu pixel. Chưa nhận TIFF, ảnh động, ảnh 16 bit hoặc số thực. Máy chủ xác minh định dạng qua nội dung ảnh. Ảnh không được lưu xuống đĩa.

Kết quả JSON có:

| Trường | Ý nghĩa |
|---|---|
| `threshold` | Ngưỡng nguyên 0–255 |
| `width`, `height` | Kích thước sau áp dụng EXIF orientation |
| `mask_png` | Mặt nạ PNG data URL, 0 là nền và 255 là đối tượng |
| `grayscale_png` | Ảnh xám thực tế dùng tính ngưỡng |
| `histogram` | 256 tần suất mức xám |
| `foreground_pixels`, `foreground_fraction` | Số lượng và tỷ lệ pixel thuộc đối tượng, không phải số hạt |
| `threshold_ms` | Thời gian chạy phần Otsu và áp dụng chiều đối tượng; không gồm giải mã/mã hóa ảnh hoặc mạng |
| `warnings`, `conventions` | Cảnh báo và quy ước xử lý |

Lỗi trả JSON `{"error":"..."}` với HTTP 400 (đầu vào không hợp lệ), 404 (API không tồn tại), 408 (hết thời gian nhận dữ liệu), 413 (body quá lớn), hoặc 415 (Content-Type không phù hợp).

## Quy ước thuật toán

Phần lõi tại `src/algorithms.py` tự dựng histogram và chọn cực đại phương sai giữa lớp, không gọi Otsu có sẵn trong thư viện. Khi nhiều ngưỡng đồng hạng, chọn ngưỡng đầu tiên. Foreground sáng dùng `I > T`, foreground tối dùng `I <= T`; ảnh đồng nhất được xử lý riêng bằng mask rỗng ở cả hai chiều và có cảnh báo.

Ảnh được áp dụng EXIF orientation, ghép alpha lên nền trắng rồi chuyển xám bằng Pillow `L`. Ảnh truyền tới API giữ nguyên độ phân giải; canvas trên web có thể thu nhỏ để hiển thị. Cần thống nhất quy tắc chuyển xám này trước khi đối chiếu với Fiji. Chưa áp dụng lọc nhiễu, chuẩn hóa tương phản hoặc hậu xử lý.

Các tùy chọn liên thông, lọc diện tích, loại biên và phép đo trên giao diện chưa được truyền vào API này. Số hạt và bảng hình học giữ trống sau khi chạy Otsu. Các phương pháp khác vẫn ở chế độ xem cấu hình.

## Kiểm tra

```powershell
python -m unittest discover -s tests -v
node --check web/app.js
```

Kiểm thử gồm đối chiếu Otsu với cực tiểu phương sai trong lớp tính trực tiếp, ảnh đồng nhất, hai chiều foreground, alpha, dữ liệu lỗi/16 bit, và yêu cầu HTTP thật trên cổng tạm của loopback.
