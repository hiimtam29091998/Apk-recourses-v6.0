# KHOÁNG THẠCH v7.3 | THỢ SĂN TIỀN THƯỞNG + MỐC BOSS 1,2G

**Mã nguồn Android offline**, tích hợp HiGHS WebAssembly. Gói này là **mã nguồn**, không phải file APK đã biên dịch.

## Các thay đổi v7.3

- Mỗi ngày Thợ săn tiền thưởng (thứ Ba–Chủ nhật) có thưởng tối đa **5.000 bạc từ nhiệm vụ**; thu nhập được ghi nhận **cuối ngày**, chỉ tính vào bạc có thể sử dụng từ **ngày kế tiếp**. Tổng tối đa **30.000 bạc/kỳ**. Bạc này không chiếm hạn mức **đổi đá tím lấy bạc 250.000/tháng**.
- Trong **chu kỳ năm kỳ Thợ săn riêng**, kỳ 4 và 5 mỗi kỳ phải chi thêm **40.000 bạc** để hoàn thành phần thưởng cốt lõi; tổng **80.000 bạc/chu kỳ**. Phí được lên lịch vào một ngày có đủ bạc trong thời gian kỳ đó. Sáu lượt cốt lõi (mỗi lượt 5.000 bạc) vẫn là chi phí riêng.
- Trường **“Kỳ Thợ săn đầu tiên trong dự báo (1–5)”** chỉ vị trí của lần Thợ săn đầu tiên *sau ngày bắt đầu*, không nhất thiết là kỳ #1. Nếu không biết vị trí thực tế, người dùng phải xác minh; mặc định 1 chỉ là một giả định để bắt đầu nhập liệu.
- Có chế độ dự báo hoàn thành toàn bộ nhiệm vụ hằng ngày hoặc không nhận thưởng, kèm danh sách các ngày bỏ lỡ. Khi chọn ngày bắt đầu ở giữa một sự kiện Thợ săn, không cộng thưởng của những ngày đã qua. Có ô nhập **đã trả phí 40.000 trong kỳ đang diễn ra** để tránh thanh toán trùng.
- Công thức boss sửa thành **1,2G → 2G → 5G → 7,2G → 14G → 24,5G**, mỗi khoảng chia 100 bậc, mỗi bậc thưởng 60 đá, đúng **6,12G = 15.000 đá**. Chưa có quy tắc cho trên 24,5G nên bộ giải từ chối giá trị đó.

## Các quy tắc v7.2 giữ nguyên

- Chọn ngày bắt đầu/kết thúc, nhập **số dư thực tế đầu ngày**, đá tím/bạc/vàng đang có, hạn mức bạc đã đổi và lượt đổi vàng đã dùng trong tháng bắt đầu.
- Chọn một trong bốn sự kiện của tuần bắt đầu; các tuần tương lai chạy liên tục theo thứ tự **Chợ lấp lánh → Trường bắn → Chuẩn bị toàn diện → Thợ săn tiền thưởng**; không có chức năng đoán tuần nghỉ.
- Mỗi Chợ có 6 lượt cốt lõi ×5.000 bạc và tối đa **12 lượt bổ sung ×10.000 bạc**.
- Mỗi kỳ Chuẩn bị toàn diện phải trả 2 lượt **bằng một loại tiền duy nhất**: tổng 10.000 đá tím **HOẶC** 1.000 vàng. Nếu đã mua 1 lượt, số dư đầu ngày và phương thức đã dùng được giữ nguyên, không thanh toán trùng.
- Thứ tự tối ưu chính: hoàn thành phần thưởng cốt lõi → số lượt cốt lõi → lượt Chợ thêm → lượt đổi vàng → ưu tiên Chợ sớm → lịch thanh toán hợp lệ.
- Bốn ngôn ngữ: **Tiếng Việt / English / 繁體中文 / 日本語**. Giao diện và báo cáo xuất CSV, Excel, in PDF bằng trình duyệt/WebView.

## Chạy kiểm thử mã nguồn

```bash
python -m pip install 'scipy>=1.11,<2' xlsxwriter
python -m unittest discover -s tests -p 'test_v73_hunter.py' -v
node tests/test_boss_milestones.js
node tests/test_v73_hunter.js
python tests/test_export_schema.py
```

Các tập kiểm thử JS gọi Python/SciPy làm bộ giải MILP kiểm chứng; trên Android, HiGHS WebAssembly được đóng gói từ `highs@1.15.4` trong **GitHub Actions**. Vì vậy để tạo APK, hãy đẩy dự án lên GitHub, mở Actions và dùng workflow `Build Khoang Thach v7.3 Android APK`.

Mã nguồn quan trọng: `app/src/main/assets/optimizer.js`, `app/src/main/assets/app.js`, `reference/optimizer_dynamic.py`, `tests/test_v73_hunter.*`, `.github/workflows/build-apk.yml`.

## Giới hạn đã công bố

- Khoản 5.000 bạc nhiệm vụ dự kiến có được **khi hoàn thành hết nhiệm vụ**; ứng dụng không thể tự xác minh trong game. Có thể tắt dự báo hoặc nhập các ngày không hoàn thành.
- Phí 40.000 kỳ Thợ săn thứ 4/5 là điều kiện để **đánh dấu hoàn thành phần thưởng cốt lõi** của kỳ. Nếu bạn chỉ mua một phần, bộ tối ưu không tự áp phí cho kỳ chưa hoàn thành.
- Lịch sự kiện tương lai dự báo liên tục từ mốc người dùng chọn; tuần nghỉ không được đoán tự động.
- APK chưa được tạo hoặc kiểm thử trên điện thoại trong lần cập nhật này. Cần xác minh GitHub Actions build thành công.

Xem `UPGRADE_v7_3.md` để cập nhật từ mã nguồn v7.2.
