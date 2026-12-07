# KHOÁNG THẠCH v7.2 | ĐỒNG BỘ SỰ KIỆN + THANH TOÁN TRỌN GÓI

Phiên bản nền **v7.1.1 Boss Update**, giữ mốc thưởng 2G → 5G → 7,2G → 14G → 24,5G; đặc biệt 6,12G = 15.000 đá tím.

## 1. Chọn sự kiện của tuần bắt đầu

Ứng dụng có 4 lựa chọn: Trường bắn đoạt bảo, Chuẩn bị toàn diện, Thợ săn tiền thưởng, Chợ lấp lánh. Chu kỳ cố định: **Chợ → Trường bắn → Chuẩn bị → Thợ săn → Chợ**. Chọn đúng sự kiện của tuần có *ngày bắt đầu*; các tuần tiếp theo được dự báo **liên tục**, không cần và không có ô đánh dấu tuần nghỉ. Nếu thực tế có tuần nghỉ, tại lần cập nhật trạng thái tiếp theo hãy chọn lại đúng sự kiện tuần hiện tại.

## 2. Chuẩn bị toàn diện

Một kỳ gồm 2 lượt, phải dùng **duy nhất một** trong hai phương thức: `2 × 5.000 đá tím` hoặc `2 × 500 khối vàng`. Không cho phép trả 1 lượt bằng đá và 1 lượt bằng vàng trong cùng kỳ. Nếu đã mua một lượt trước ngày bắt đầu, điền số lượt đã mua = 1 và chọn phương thức cũ (**đá tím** hoặc **vàng**); số dư đầu ngày đã phản ánh chi phí trước đó. Thuật toán chỉ thanh toán lượt còn lại.

## 3. Nhập số dư đầu ngày

Điền đá tím, bạc, **vàng** và hạn mức đổi bạc/vàng đã dùng trong **tháng bắt đầu**. Mỗi tháng được đổi tối đa 250.000 bạc và 24 lượt × 500 vàng, tốn 5.000 đá tím mỗi lượt. Vàng có thể để dành qua nhiều tháng và dùng cho Chuẩn bị toàn diện; vàng mua được **không phải tất cả là vàng còn lại**.

## 4. Thứ tự ưu tiên

Tối đa hóa số sự kiện cốt lõi → số lượt cốt lõi → lượt Chợ thêm (tối đa 12/kỳ) → số lượt đổi vàng → Chợ diễn ra sớm → khi bằng nhau, ưu tiên sử dụng đá tím cho Chuẩn bị toàn diện nếu khả thi → lịch đổi thuận tiện. Không hy sinh mục tiêu ưu tiên cao hơn để mua thêm vàng.

## 5. Bốn ngôn ngữ và báo cáo

Giao diện: `Tiếng Việt / English / 繁體中文 / 日本語`. Xuất CSV và Excel theo ngôn ngữ báo cáo; PDF qua hộp thoại in. Báo cáo thể hiện **vàng đổi được / vàng chi / vàng còn cuối kỳ**.

## 6. Xây dựng Android APK trên GitHub

Đưa gói PATCH vào gốc repository đang chứa mã nguồn **v7.1.1**; giải nén đè, rồi chạy:

```bash
bash tools/apply_patch.sh
python -m pip install --quiet scipy xlsxwriter
python -m unittest discover -s tests -p 'test_v72_features.py' -v
node tests/test_v72_features.js
git add -A
git commit -m "Release Khoang Thach v7.2"
git push origin HEAD:main
```

Workflow của GitHub sẽ tải HiGHS WASM, kiểm thử, rồi build debug APK. **Mã nguồn phát hành tại đây chưa phải APK và chưa được kiểm thử cài đặt trên thiết bị.**

## 7. Cảnh báo dự báo

Mô hình chỉ biết các tuần liên tục sau sự kiện đã chọn; tuần nghỉ trong tương lai không được dự báo. Các nguồn thu trong ngày chỉ được dùng sau khi thực sự nhận được. Sát thương boss trên 24,5G chưa có quy tắc thưởng được xác nhận và sẽ báo lỗi, không tự bịa mức thưởng.

## Mã nguồn

- `app/src/main/assets/optimizer.js`: mô hình MILP/HiGHS WASM.
- `reference/optimizer_dynamic.py`: bộ giải Python/SciPy kiểm chứng.
- `tests/test_v72_features.*`: kiểm thử xác nhận quy tắc.
- `.github/workflows/build-apk.yml`: tạo APK trong GitHub Actions.
