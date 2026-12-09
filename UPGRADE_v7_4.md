# Nâng cấp v7.3 lên v7.4

1. Sao lưu JSON hồ sơ trong ứng dụng.
2. Giải nén PATCH **tại thư mục gốc** repository đang chứa v7.3.
3. Chạy `git add -A && git commit -m "Add v7.4 optional ticket optimization" && git push origin HEAD:main`.
4. Mở GitHub Actions để build bản mới; tải artifact sau khi workflow xanh.
5. Mở lại ứng dụng, chọn "Tự tối ưu vé", dự phòng 0/25K/50K và nhập số lượt vé đã mua tháng đầu.
6. Không dùng kết quả của v7.3 để đối chiếu chi phí 40K vì khoản đó đã được bỏ.
