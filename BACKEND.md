# Backend ngưỡng hóa và phân tích hạt

## Phạm vi mở rộng

Web và API chung đã hỗ trợ sáu phương pháp: Global threshold cố định, Otsu, Triangle, Local threshold (Sauvola), MoLiM, DiLiM; sau đó Connected components, Particle analysis và bốn phép đo Area, Perimeter, Circularity, Feret diameter. Endpoint Otsu cũ được giữ để tương thích.

### API phân tích chung

`POST /api/analyze`, Content-Type `application/json`:

```json
{
  "image": "data:image/png;base64,...",
  "method": "sauvola",
  "foreground": "bright",
  "parameters": {"window": 31, "k": 0.2, "r": 128},
  "analyze_particles": true,
  "connectivity": 8,
  "min_area": 20,
  "exclude_edges": false,
  "measurements": ["area", "perimeter", "circularity", "feret"]
}
```

`method`: `global`, `otsu`, `triangle`, `sauvola`, `molim`, `dilim`.
Global nhận `parameters.threshold` nguyên 0–255. Sauvola nhận `window` lẻ 3–101, `k` 0–1, `r` 1–255. MoLiM/DiLiM nhận `force` boolean. Bỏ `analyze_particles` hoặc đặt false để chỉ tạo mặt nạ thô.

Ngoài các trường ảnh và histogram, kết quả trả `parameters`, `threshold_metadata`, `threshold_summary`. Sauvola có `threshold: null`; `threshold_summary` chứa min/max/mean của bản đồ ngưỡng. Các phương pháp toàn cục trả một ngưỡng nguyên.

Khi bật phân tích hạt, kết quả có `object_count`, `raw_object_count`, `particles`, `labels_png` (ảnh nhãn màu để xem), `filtered_mask_png`, `analysis_ms` và `analysis_parameters`. Mỗi hàng có `label`, `centroid_x`, `centroid_y` và các phép đo đã chọn: `area_px`, `perimeter_grid_px`, `circularity_grid`, `feret_px`. Ảnh nhãn màu không phải dữ liệu ID nhãn để tính toán; bảng chứa ID liên tiếp sau lọc. `mask_png` luôn là mặt nạ trước lọc. Tỷ lệ pixel foreground tính trên mặt nạ thô.

### Quy ước và giới hạn mở rộng

- Gán nhãn dùng SciPy với liên thông 4/8; lọc theo diện tích và đối tượng chạm biên rồi đánh số lại nhãn. Chưa dùng watershed.
- Area đếm pixel, chu vi đếm cạnh lộ ra và tính cả biên lỗ; Circularity dùng cùng chu vi. Feret là khoảng cách cực đại trên bao lồi của góc pixel, dùng rotating calipers. Một pixel có Feret √2, hình chữ nhật 4×2 có Feret √20.
- Sauvola dùng cửa sổ vuông, padding lặp biên và độ lệch chuẩn tổng thể. Đối tượng tối được xử lý trên `255-I`, không lấy bù kết quả Sauvola của ảnh gốc. Khoảng ngưỡng khi đó ở hệ cường độ đã đảo.
- MoLiM/DiLiM theo quy tắc histogram của BioVoxxel, gồm median theo histogram/chia nguyên và nhánh intermediate mean. Ngưỡng được chuyển về thang ảnh gốc để áp dụng chiều foreground người dùng chọn. Khi đảo cường độ, T gốc = 254 − T hệ đảo để giữ phép so sánh nghiêm ngặt; T gốc có thể bằng −1. Metadata ghi nhánh, ngưỡng hệ làm việc và force thực tế. Force không áp dụng khi mode ban đầu là 0/255. Không tái tạo trạng thái median tồn dư giữa các lần gọi plugin.
- Triangle dùng đuôi dài, endpoint rỗng và dịch một bin theo mã ImageJ, nhưng không dùng shortcut bilevel chung của ImageJ. Ngưỡng được chặn trong 0–255.
- Ảnh đồng nhất trả mask rỗng cho phương pháp tự động; Global vẫn áp dụng T người dùng chọn. Histogram limited mean rỗng sau giới hạn trả lỗi, không thay bằng ngưỡng tùy ý.
- Local threshold và phân tích hạt giới hạn 4 triệu pixel. Phương pháp toàn cục nếu chỉ ngưỡng hóa giữ giới hạn 16 triệu pixel. Tối đa 2.000 đối tượng sau lọc trong một lần trả bảng.
- Đã kiểm thử nội bộ, chưa xác nhận tương đương từng pixel với Fiji. Nguồn và bản quyền tại [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Khởi động và API Otsu tương thích

Chạy từ thư mục gốc với Python và dependency trong `requirements.txt`:

```powershell
python -m pip install -r requirements.txt
python server.py
```

Mở [Particle Lab](http://127.0.0.1:8080), tải ảnh hoặc dùng ảnh mẫu, chọn Otsu rồi nhấn **Chạy Otsu**. Máy chủ phục vụ cả giao diện và API trên cùng origin, chỉ lắng nghe địa chỉ loopback. Đổi cổng bằng `python server.py --port 8081`. Không cần framework hoặc dependency mới ngoài bộ thư viện hiện tại. Đây là máy chủ phát triển cục bộ, chưa phải cấu hình triển khai production.

## API

`GET /api/health` trả trạng thái máy chủ và danh sách sáu phương pháp được hỗ trợ.

`POST /api/otsu`, Content-Type `application/json`:

```json
{
  "image": "data:image/png;base64,...",
  "foreground": "bright"
}
```

`foreground` là `bright` (mặc định) hoặc `dark`. Nhận PNG, JPEG, WEBP tĩnh và TIFF (`.tif`, `.tiff`) tối đa 10 MB, tối đa 16 triệu pixel mỗi trang. TIFF hỗ trợ ảnh 8 bit xám/màu và ảnh xám unsigned 16 bit; chưa hỗ trợ TIFF float, signed hoặc màu 16 bit. Các giới hạn 4 triệu pixel cho Local/phân tích hạt vẫn áp dụng. Máy chủ xác minh định dạng qua nội dung ảnh. Ảnh không được lưu xuống đĩa.

### TIFF và xem trước ảnh

`POST /api/preview` dùng JSON `{"image":"data:image/tiff;base64,...","page":0}`. Trả `preview_png`, `width`, `height`, `image_info`, `warnings`. Cả `/api/analyze` và `/api/otsu` cũng nhận `page` (chỉ số từ 0, mặc định trang đầu). Web hiển thị số trang từ 1 và cho chọn từng trang; không tự gộp stack thành ảnh 3D. Xem trước TIFF qua máy chủ vì trình duyệt có thể không tự giải mã TIFF.

TIFF xám unsigned 16 bit được quy đổi từng trang: `round((I-min)/(max-min)*255)`; trang đồng nhất quy đổi về 0. Preview và phân tích dùng cùng một hàm giải mã, nên cùng thang cường độ. `image_info` ghi `format`, `source_mode`, `source_bits`, `page`, `page_count`, `conversion` và `scaling` gồm min/max gốc. Ngưỡng và tham số Global/Sauvola vẫn ở thang 8 bit 0–255; đây không phải Otsu nguyên bản trên histogram 65.536 mức. Không dùng trực tiếp các ngưỡng sau quy đổi để so sánh cường độ tuyệt đối giữa các trang. TIFF 8 bit giữ nguyên mức xám; ảnh màu chuyển xám theo quy ước Pillow.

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

Phần lõi Otsu tại `src/otsu.py` tự dựng histogram và chọn cực đại phương sai giữa lớp, không gọi Otsu có sẵn trong thư viện. Khi nhiều ngưỡng đồng hạng, chọn ngưỡng đầu tiên. Foreground sáng dùng `I > T`, foreground tối dùng `I <= T`; ảnh đồng nhất được xử lý riêng bằng mask rỗng ở cả hai chiều và có cảnh báo.

Ảnh được áp dụng EXIF orientation, ghép alpha lên nền trắng rồi chuyển xám bằng Pillow `L`. Ảnh truyền tới API giữ nguyên độ phân giải; canvas trên web có thể thu nhỏ để hiển thị. Cần thống nhất quy tắc chuyển xám này trước khi đối chiếu với Fiji. Chưa áp dụng lọc nhiễu, chuẩn hóa tương phản hoặc hậu xử lý.

Endpoint `/api/otsu` mặc định chỉ trả mặt nạ để tương thích. Web dùng `/api/analyze` với phân tích hạt bật để nhận số đếm và bảng hình học.

## Kiểm tra

```powershell
python -m unittest discover -s tests -v
node --check web/app.js
```

Kiểm thử gồm đối chiếu Otsu với cực tiểu phương sai trong lớp tính trực tiếp, ảnh đồng nhất, hai chiều foreground, alpha, dữ liệu lỗi/16 bit, và yêu cầu HTTP thật trên cổng tạm của loopback.

## Tổ chức mã nguồn

Các thuật toán/phép đo được tách thành 12 module; xem [src/README.md](src/README.md). `src/algorithms.py` và `src/limited_mean.py` chỉ giữ giao diện tương thích cho import cũ.
