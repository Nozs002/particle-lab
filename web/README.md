# Particle Lab — giao diện web

Giao diện HTML/CSS/JavaScript thuần, đã kết nối API ngưỡng hóa và phân tích hạt bằng Python. Không cần cài dependency JavaScript; backend dùng `requirements.txt` ở thư mục gốc.

Chạy từ thư mục gốc dự án:

```powershell
python server.py
```

Mở http://127.0.0.1:8080. Chạy qua máy chủ này để sử dụng API; mở trực tiếp HTML hoặc máy chủ static chỉ xem được giao diện.

Giao diện đã kết nối `/api/analyze` cho đủ phạm vi 12 nội dung:

- Sáu phương pháp ngưỡng hóa: Global cố định, Otsu, Triangle, Local (Sauvola), MoLiM, DiLiM.
- Gán nhãn liên thông 4/8, lọc diện tích tối thiểu và loại đối tượng chạm biên.
- Chọn Area, Perimeter, Circularity, Feret; hiển thị bảng từng đối tượng và thống kê trung bình.

Ảnh ban đầu và 16 nhãn là minh họa. Sau khi nhấn chạy, mặt nạ thô, nhãn sau lọc, bảng và số đếm là dữ liệu API thực tế. Đổi cấu hình làm kết quả cũ mất hiệu lực. Tham số chỉ hiển thị cho phương pháp tương ứng. Mặt nạ trước lọc có thể chứa nhiều vùng hơn ảnh nhãn sau lọc.

Chỉ dùng đơn vị pixel. Chu vi đếm cạnh pixel; Feret từ bao lồi góc pixel. Local threshold và phân tích hạt giới hạn 4 triệu pixel; tối đa 2.000 đối tượng sau lọc. MoLiM/DiLiM chưa xác nhận tương đương end-to-end với Fiji. Chi tiết API, quy ước và giới hạn tại [BACKEND.md](../BACKEND.md).

Tải bằng nút chọn hoặc kéo thả cả `.tif`/`.tiff`, kể cả khi trình duyệt không nhận MIME của tệp. TIFF được giải mã ở backend rồi trả PNG xem trước. Hỗ trợ TIFF xám/màu 8 bit, xám unsigned 16 bit và chọn từng trang của TIFF nhiều trang. Ảnh 16 bit quy đổi min–max từng trang về 8 bit; thông báo bên dưới tên tệp ghi rõ quy đổi và trang đang xử lý. Tệp tối đa 10 MB; TIFF float, signed và màu 16 bit chưa hỗ trợ.

Font Be Vietnam Pro tải từ Google Fonts; khi ngoại tuyến dùng sans-serif hệ thống.
