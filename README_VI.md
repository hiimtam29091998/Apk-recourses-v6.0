# KHOÁNG THẠCH v7.4 - TỐI ƯU VÉ SỰ KIỆN

Gói này là **mã nguồn**, chưa phải APK đã kiểm chứng trên điện thoại.

## Thay đổi chính

- **Thợ săn tiền thưởng:** không mua thêm 40.000 bạc ở kỳ 4/5. Đây là phần thưởng **tùy chọn**; vẫn hoàn thành đủ 6 lượt cốt lõi bằng 30.000 bạc/kỳ. Nhiệm vụ thưởng 5.000 bạc mỗi ngày ở cuối ngày vẫn giữ, không cộng vào hạn mức đổi 250.000 bạc/tháng.
- **Vé thường:** 5.000 đá/vé, tối đa 4 vé/tháng.
- **Vé Chuẩn bị toàn diện thêm:** 5.000 đá/vé, 20 lượt/tháng tính cả 2 lượt cốt lõi. Mặc định **18 lượt thêm** mỗi tháng. Tháng bắt đầu có thể nhập tổng số lượt đã dùng.
- **Vé cao cấp:** 20.000 đá/vé, tối đa 2 vé/tháng.
- Thứ tự khóa cấp MILP: **cốt lõi → lượt Chợ thêm (12/kỳ) → đổi vàng (24 lượt/tháng) → Chợ sớm → vé 5K thường → vé Chuẩn bị 5K → vé 20K → lịch giao dịch**.
- Vé mua **cuối mỗi tháng**. Ứng dụng có ba chế độ dự phòng đá tím: 0, 25.000 (mặc định), 50.000; sau lần mua vé đầu tiên, số dư đá mỗi ngày phải giữ tối thiểu mức dự phòng đã chọn.
- Giữ nguyên boss **1,2G → 2G → 5G → 7,2G → 14G → 24,5G**, với **6,12G = 15.000 đá**, Chuẩn bị toàn diện trọn gói bằng 10.000 đá hoặc 1.000 vàng (không trộn), ngày bắt đầu/kết thúc tùy chỉnh, bốn ngôn ngữ Việt / English / 繁體中文 / 日本語.

## Giả định chưa được người chơi xác nhận

- Vé có thể để dành qua tháng khác và **không hết hạn**.
- Hạn mức 4/2 vé được làm mới vào đầu mỗi tháng.
- Mỗi tháng sau tháng khởi đầu dành trước 2 trên 20 lượt Chuẩn bị toàn diện cho phần cốt lõi, nên số lượt bổ sung tối đa là 18. Tháng khởi đầu nhập tổng lượt đã dùng.
- Mỗi loại vé thường 5K được xem là một đơn vị trong hạn mức 4 tổng; người chơi tự chọn vé cho từng sự kiện tương ứng.
- Phần thưởng từ vé mua thêm **chưa được cộng vào thu nhập tài nguyên**, vì chưa có công thức thưởng mới từ các vé đó.
- Khoản 40.000 bạc đã thanh toán trước ngày chốt vẫn nằm trong số dư bạc thực tế nhập; không hoàn tiền.

## Kiểm thử

```bash
python -m pip install 'scipy>=1.11,<2' xlsxwriter
python -m unittest discover -s tests -p 'test_v74_tickets.py' -v
node tests/test_v74_tickets.js
node tests/test_boss_milestones.js
python tests/test_export_schema.py
```

Một số test v7.3 cũ vẫn có mặt cho lịch sử nhưng giả định cũ **40K bắt buộc** đã hết hiệu lực, không chạy những bài thử đó làm tiêu chí phát hành. Workflow v7.4 chạy các bài mới. Với kế hoạch nhiều năm, khả năng chứng minh tối ưu của HiGHS phụ thuộc hiệu năng thiết bị; bộ giải sẽ thông báo lỗi nếu không chứng minh được, không tự tạo lịch giả.

## Phát hành Android

Đưa mã nguồn lên GitHub, chạy `.github/workflows/build-apk.yml`. Workflow lấy HiGHS WebAssembly trước khi kiểm thử và biên dịch. APK chỉ có thể xác nhận sau khi workflow đạt xanh và thử trên thiết bị.
