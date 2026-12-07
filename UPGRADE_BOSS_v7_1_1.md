# HƯỚNG DẪN CẬP NHẬT BOSS

Áp dụng với repository đang sử dụng Khoáng Thạch v7.1 FINAL.

Tải `KhoangThach_v7_1_1_Boss_PATCH_GitHub.zip` vào thư mục gốc Codespaces.

```bash
cd "$(git rev-parse --show-toplevel)"
unzip -o KhoangThach_v7_1_1_Boss_PATCH_GitHub.zip
rm KhoangThach_v7_1_1_Boss_PATCH_GitHub.zip
git add -A
git commit -m "Update boss rewards 2G-24.5G, 6.12G=15000"
git push origin HEAD:main
```

GitHub Actions tự kiểm thử rồi build APK khi push lên nhánh main (nếu Actions được bật).
Artifact dự kiến: `Khoang-Thach-v7.1.1-Boss-APK`.

Thay đổi cốt lõi: mốc boss 2G/5G/7.2G/14G/24.5G; 6.12G=15,000 đá.
Mốc tối đa **được xác nhận** 24.5G; vượt ngưỡng báo lỗi, không đoán thưởng.
Sau cập nhật, **tính lại các kế hoạch cũ** vì dự báo tài nguyên thay đổi.
