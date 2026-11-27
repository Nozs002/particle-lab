# Particle Lab

Ứng dụng thử nghiệm ngưỡng hóa ảnh và phân tích hạt bằng Python, với giao diện HTML/CSS/JavaScript.

## Chức năng

- Tải ảnh, xem trước và chạy ngưỡng hóa Otsu qua API Python.
- Thư viện Otsu, Sauvola và pipeline gán nhãn liên thông 8, lọc diện tích, đo diện tích, tâm, chu vi lưới pixel và circularity.
- Thí nghiệm trên ảnh tổng hợp, xuất mặt nạ, nhãn, bảng đo, IoU/Dice, chỉ số ghép đối tượng và thời gian chạy.

API web hiện chỉ thực thi Otsu. Các phương pháp khác và phân tích hạt trên giao diện chưa kết nối backend; bảng đo chưa có kết quả thật. Pipeline phân tích hạt chạy qua script Python. Triangle, MoLiM, DiLiM và Feret chưa được triển khai.

## Cài đặt

Cần Python và pip. Môi trường hiện tại đã kiểm thử với Python 3.14.

```powershell
git clone https://github.com/Nozs002/particle-lab.git
cd particle-lab
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Trên macOS/Linux, kích hoạt môi trường bằng `source .venv/bin/activate`.

## Chạy ứng dụng

```powershell
python server.py
```

Mở [http://127.0.0.1:8080](http://127.0.0.1:8080), tải ảnh, chọn Otsu và chạy xử lý. Máy chủ chỉ lắng nghe trên localhost.

Có thể đổi cổng bằng `python server.py --port 8081`.

## Chạy thí nghiệm

```powershell
python run_experiments.py
```

Kết quả được tạo trong `results/synthetic/`, gồm ảnh đầu vào, nhãn tham chiếu, mặt nạ, bảng đo, ảnh so sánh, metric, thời gian và thông tin môi trường. Đây là dữ liệu phát triển tổng hợp, chưa phải đánh giá chất lượng trên ảnh thực hoặc đối chiếu Fiji/ImageJ.

Để đánh giá sáu thuật toán trên dataset gồm các file `.npy` ghép cặp trong `dataset/images/` và `dataset/gt/`:

```powershell
python evaluate_dataset.py
```

Kết quả trung bình theo thuật toán được lưu vào `results/dataset_metrics.csv`; các lỗi riêng lẻ (nếu có) được ghi vào `results/dataset_metrics_errors.csv`. Script giả định ảnh float được chuẩn hóa về `[0, 1]`, GT dùng `0` cho foreground tối, và đảo ảnh trước khi phân ngưỡng theo quy ước foreground sáng của project. Các metric dùng `src/evaluation.py`, ghép object tại IoU `0.5` và lọc component dự đoán nhỏ hơn 20 pixel. Có thể đổi thư mục dữ liệu hoặc các thiết lập này bằng `python evaluate_dataset.py --help`.

### Đánh giá BBBC2018

Dataset BBBC2018 gốc trong `dataset/bbbc_dataset2018/` được giữ nguyên. Chuẩn bị một ảnh grayscale uint8 cho mỗi ảnh, mask hợp pixel (foreground lưu là 0) và bản đồ nhãn instance riêng để tính metric object:

```powershell
python prepare_bbbc2018.py
python evaluate_dataset.py `
  --images-dir dataset/bbbc2018_eval/images `
  --gt-dir dataset/bbbc2018_eval/gt `
  --instance-gt-dir dataset/bbbc2018_eval/instance_gt `
  --foreground-polarity bright `
  --output results/bbbc2018_metrics.csv
```

Ảnh grayscale uint8 được giữ nguyên cường độ; BBBC dùng foreground sáng nên cần chọn `--foreground-polarity bright` (dataset cũ mặc định là `dark`). Pixel IoU/Dice được tính trên mask hợp; số lượng object, precision/recall/F1 dùng nhãn từ từng mask gốc để không gộp các tế bào chỉ vì chúng chạm nhau. Các mask gốc trong `masks/` không bị xóa hay sửa. Mask instance chồng pixel (nếu có) được phân xử theo thứ tự tên file tăng dần; số pixel chồng lấp được in ra khi chuẩn bị dữ liệu.

## Cấu trúc mã nguồn

```text
src/                 Thuật toán và dịch vụ Otsu
web/                 Giao diện HTML/CSS/JavaScript
server.py            Máy chủ web và JSON API
run_experiments.py   Thí nghiệm trên ảnh tổng hợp
requirements.txt     Thư viện Python
BACKEND.md           Đặc tả API và quy ước xử lý ảnh
```

Chi tiết API xem [BACKEND.md](BACKEND.md); hướng dẫn giao diện xem [web/README.md](web/README.md).

## Quy ước

- Pipeline thuật toán dùng ảnh mức xám 2D uint8, foreground sáng với phép so sánh `I > T`.
- Otsu chọn cực đại đầu tiên khi hòa điểm; ảnh hằng trả mặt nạ rỗng.
- Sauvola mặc định dùng cửa sổ vuông 31×31, padding lặp biên, `k=0.2`, `R=128`.
- Chu vi tính theo cạnh pixel; circularity không mặc định tương đương phép đo ImageJ.

Thư mục kiểm thử, báo cáo và kết quả sinh tự động được giữ ngoài repository.

## Cấu trúc mã thuật toán

Mã được tách thành 12 module theo tên thuật toán/phép đo. Xem [cấu trúc và cách import](src/README.md).
