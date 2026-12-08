# NÂNG CẤP KHOÁNG THẠCH v7.2 → v7.3

**Chỉ sử dụng PATCH nếu repository đã ở v7.2**. Nếu repository là v7.1.1 hoặc cũ hơn, dùng gói **Android Source v7.3 đầy đủ** để tránh bỏ sót mã nguồn thanh toán Chuẩn bị toàn diện.

1. Tải `KhoangThach_v7_3_PATCH_GitHub.zip` vào thư mục gốc GitHub Codespaces (cùng cấp `app/`, `tests/`, `.github/`).
2. Mở Terminal và chạy:

```bash
cd "$(git rev-parse --show-toplevel)"
git pull --ff-only origin main
unzip -o KhoangThach_v7_3_PATCH_GitHub.zip
rm KhoangThach_v7_3_PATCH_GitHub.zip
bash tools/apply_patch.sh
python -m pip install --quiet 'scipy>=1.11,<2' xlsxwriter
python -m unittest discover -s tests -p 'test_v73_hunter.py' -v
node tests/test_boss_milestones.js
node tests/test_v73_hunter.js
git add -A
git commit -m "Update Hunter silver and boss reward rules v7.3"
git push origin HEAD:main
```

3. Mở tab **Actions**, chọn workflow `Build Khoang Thach v7.3 Android APK` và xem kết quả. Nếu thành công, tìm artifact `Khoang-Thach-v7.3-APK` và tải xuống để giải nén file `app-debug.apk`.

**Các ô mới:** vị trí chu kỳ Thợ săn đầu tiên 1–5, chế độ nhiệm vụ `all/none`, ngày bỏ lỡ nhiệm vụ, trạng thái phí 40.000 đã trả trong kỳ hiện tại. Các hồ sơ cũ sẽ được tải với giả định vị trí kỳ đầu = 1. Cần thay đúng theo lịch sự kiện thật của bạn.

**Tại sao số vàng thay đổi?** Mỗi ngày hoàn thành nhiệm vụ Thợ săn tạo thêm bạc độc lập với giới hạn đổi bạc, nhưng kỳ thứ 4 và 5 chi thêm 40.000 bạc. Cả hai được hạch toán theo ngày; bộ giải có thể giảm nhu cầu đổi bạc từ đá tím và phân bổ đá tím sang vàng.
