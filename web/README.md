# Particle Lab — giao diện web

Giao diện HTML/CSS/JavaScript thuần, đã kết nối API Otsu bằng Python. Không cần cài dependency JavaScript; backend dùng `requirements.txt` ở thư mục gốc.

Chạy từ thư mục gốc dự án:

```powershell
python server.py
```

Mở http://127.0.0.1:8080. Chạy qua máy chủ này để sử dụng API; mở trực tiếp HTML hoặc máy chủ static chỉ xem được giao diện.

Giao diện v0.2 phản ánh phạm vi 12 nội dung theo ba giai đoạn:

- Ngưỡng hóa: Global threshold cố định, Otsu, Triangle, Local threshold (Sauvola), MoLiM và DiLiM.
- Phân tích: Connected components với liên thông 4/8; Particle analysis với diện tích tối thiểu và tùy chọn loại đối tượng chạm biên.
- Đo hình học: Area, Perimeter, Circularity và Feret diameter. Có thể chọn các cột đo sẽ hiển thị trong bảng.

Tham số xuất hiện theo phương pháp: T cho Global, cửa sổ/k/R cho Sauvola, force cho MoLiM/DiLiM. Có lựa chọn chiều đối tượng sáng/tối và tóm tắt quy trình đang chọn. Chức năng đặt lại khôi phục toàn bộ cấu hình.

Đã có tải ảnh bằng bộ chọn hoặc kéo thả, kiểm tra định dạng và dung lượng, xem trước ảnh, các tab ảnh gốc/mặt nạ/nhãn và so sánh. Mặt nạ, nhãn màu và 16 hạt ban đầu là minh họa tổng hợp, không phải kết quả thuật toán. Đổi cấu hình không tính lại ảnh mẫu. Ảnh tải lên chỉ có ảnh gốc; tab mặt nạ/nhãn hiển thị trạng thái chờ.

Otsu đã kết nối API Python: gửi ảnh gốc, nhận mặt nạ thô, ngưỡng, tỷ lệ pixel foreground và thời gian ngưỡng hóa. Các phương pháp còn lại chỉ cấu hình giao diện. Mặt nạ thật được hiển thị sau khi chạy Otsu, thay cho minh họa. Các tùy chọn phân tích hạt chưa áp dụng; bảng đo và số hạt giữ trống sau xử lý. Feret chỉ đường kính kẹp cực đại, không phải MinFeret. Chỉ dùng đơn vị pixel ở giai đoạn này. Chi tiết tại [BACKEND.md](../BACKEND.md).

Font Be Vietnam Pro tải từ Google Fonts; khi ngoại tuyến dùng sans-serif hệ thống.
