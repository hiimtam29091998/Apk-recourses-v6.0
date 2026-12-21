# KHOÁNG THẠCH v7.5

Phiên bản mã nguồn Android; chưa phải APK đã kiểm chứng trên điện thoại.

## Quy tắc mới cho acc chính

- Chợ lấp lánh: 6 lượt cốt lõi × 5.000 bạc, thêm tối đa 7 × 10.000 bạc. Kỳ đầy đủ 6 ngày: 360 xu miễn phí + 480 xu cốt lõi + 700 xu bổ sung = 1.540 xu, chi 100.000 bạc. Lượt đã mua trong kỳ đang diễn ra được giữ nguyên, kể cả khi đã mua hơn 7.
- Không tự chi 1.000 vàng hay 10.000 đá cho Chuẩn bị toàn diện. Tuần này vẫn nằm trong vòng 4 tuần và vẫn nhận boss; không tính vào số sự kiện cốt lõi tự động. Người chơi tự sử dụng vé.
- Tối ưu theo thứ tự: cốt lõi 3 sự kiện còn lại → Chợ thêm 7/kỳ → Gold Brick 24/tháng → Chợ sớm → Total Mobilization Pack Voucher (5.000 đá, 20/tháng) → Advanced Battle Pass Voucher I (5.000 đá, 4/tháng) → Premium Battle Pass Voucher I (20.000 đá, 2/tháng) → lịch giao dịch. Mỗi tháng chỉ được mua Advanced khi tổng vé CP đã đủ 20; chỉ được mua Premium khi đã đủ 20 CP và 4 Advanced. Số lượt mua đã dùng trong tháng khởi đầu tính vào hạn mức.
- Mua vé vào cuối tháng hoặc ngày cuối kế hoạch nếu tháng chưa kết thúc. Mức dự phòng đá 0/25.000/50.000 giữ sau lần mua vé đầu tiên. Đổi vàng dồn cuối tháng hoặc ngày cuối kế hoạch; không tự chi vàng.
- Thợ săn: 6 lượt cốt lõi bằng 30.000 bạc/kỳ; 5.000 bạc nhiệm vụ mỗi ngày vào cuối ngày, chỉ tiêu từ ngày tiếp theo, ngoài hạn mức đổi 250.000 bạc/tháng. Không mua thêm 40.000 bạc ở kỳ 4/5.
- Giữ boss 1,2G → 2G → 5G → 7,2G → 14G → 24,5G, 6,12G = 15.000 đá; giữ dữ liệu đầu ngày, lịch sự kiện thực tế, 4 ngôn ngữ, sao lưu JSON và báo cáo.

## Khi nâng cấp từ v7.4

Sao lưu JSON trước khi cài. Nếu hồ sơ cũ có 2 lượt vé CP đã mua mặc định thì sửa thành số mua THỰC TẾ (có thể là 0). Không sửa lịch sử mua hàng thật. Tính lại tất cả kế hoạch theo v7.5; không dùng kết quả cũ làm kết quả mới.

## Giả định

Vé tích lũy qua tháng, không hết hạn; không dự báo phần thưởng nhận được khi dùng các vé, vì thiếu công thức. Xu Chợ của một kỳ đầy đủ gồm cả 60 xu miễn phí mỗi ngày; nếu đã giữa kỳ giả định ngày trước đó đã nhận xu. Nếu kết thúc kế hoạch giữa kỳ, dự báo chỉ tính tới ngày kết thúc. Không thay đổi thứ tự sự kiện trừ khi người dùng nhập tuần bắt đầu mới.

## Kiểm thử và build

```bash
python -m pip install 'scipy>=1.11,<2' xlsxwriter
python -m unittest discover -s tests -p 'test_v75_rules.py' -v
node tests/test_v75_rules.js
node tests/test_boss_milestones.js
python tests/test_export_schema.py
```

Test Python/JS trong máy phát triển dùng SciPy HiGHS; Android không cần SciPy. Các test của phiên bản cũ được giữ làm lịch sử. GitHub Actions đóng gói highs.js/highs.wasm từ highs@1.15.4, chạy test bằng WASM thật rồi build APK debug ARM64. Chỉ coi APK đã kiểm chứng sau workflow thành công và thử trên thiết bị.

Xem UPGRADE_v7_5.md để cập nhật.
