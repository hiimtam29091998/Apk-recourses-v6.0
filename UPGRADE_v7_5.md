# Nâng cấp Khoáng Thạch v7.5.0

1. Trên app v7.4, xuất JSON sao lưu hồ sơ và các kế hoạch.
2. Sao lưu repository bằng commit/branch trước khi áp dụng patch.
3. Giải nén KhoangThach_v7_5_PATCH_GitHub.zip vào thư mục gốc repo Android, ghi đè file trùng, giữ nguyên các file còn lại. Hoặc dùng ZIP mã nguồn Android đầy đủ cho repo mới.
4. Trong Git Bash/Linux chạy `bash tools/apply_patch.sh` để kiểm tra. Commit và push lên nhánh main; GitHub Actions sẽ chạy các bài test, lấy HiGHS WASM và build APK.
5. Vào Actions → Build Khoang Thach v7.5 Android APK → tải artifact Khoang-Thach-v7.5-APK sau khi job xanh. Giải nén để lấy app-debug.apk.
6. Cài thử trên Android. Nếu chữ ký bản cũ và mới khác nhau, đừng gỡ bản cũ trước khi có file sao lưu JSON; cần build dùng cùng khóa ký nếu muốn cài đè.
7. Mở app, nhập hoặc khôi phục số dư đầu ngày và hạn mức mua thực tế. Kiểm tra riêng số vé CP đã mua trong tháng đầu tiên (không tự trừ hai lần). Tính lại.

## Điều kiện nghiệm thu

- 3 nhóm cốt lõi, 7 Chợ thêm, 1.540 xu/kỳ đủ 6 ngày.
- CP tự thực hiện, không tự tiêu vàng/đá cho CP; vẫn đủ bốn tuần lịch boss.
- Gold Brick 24/tháng; CP tối đa 20, rồi Advanced tối đa 4, cuối cùng Premium tối đa 2; kiểm tra hạn mức tháng khởi đầu.
- Không âm tồn kho. Bạc nhiệm vụ ngày nào chỉ dùng được từ ngày sau.
- Báo cáo Excel/CSV và giao diện 4 ngôn ngữ.
- Xem README_VI.md về giả định và phạm vi kiểm thử.
