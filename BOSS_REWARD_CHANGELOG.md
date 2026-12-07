# Khoáng Thạch v7.1.1 Boss Update

Cập nhật lần cuối: 07/12/2026.

## Phần thưởng hằng tuần

| Sát thương | Thưởng đá tím |
|--|--:|
| < 2G | 0 |
| 2G | 6.000 |
| 5G | 12.000 |
| 6,12G (đã xác nhận trong game) | 15.000 |
| 7,2G | 18.000 |
| 14G | 24.000 |
| 24,5G | 30.000 |

Bước trong các dải: 2–5G: 30.000.000; 5–7,2G: 22.000.000; 7,2–14G: 68.000.000; 14–24,5G: 105.000.000 điểm sát thương.
Mỗi bước hoàn thành +60 đá, cộng nền +6000 từ 2G; không tự dự đoán trên 24,5G.

## Khả năng tương thích

Dựa trên mã nguồn Android v7.1 FINAL, giữ thời gian động, nhập số dư đầu ngày, 12 lượt Chợ, ưu tiên Chợ sớm và bốn ngôn ngữ.
Đây chỉ là bản cập nhật boss cho v7.1; **không bao gồm tính năng thanh toán Chuẩn bị toàn diện bằng vàng trọn gói hay chọn sự kiện của tuần đầu**, đang thuộc công việc mở rộng sau v7.1.

## Cài lên repo GitHub hiện có

Tải ZIP PATCH vào Codespaces root, `unzip -o KhoangThach_v7_1_1_Boss_PATCH_GitHub.zip`, rồi commit/push.
CI cài xlsxwriter trước khi test, kiểm tra 20 mốc thưởng, bài test ngày động, HiGHS WASM và Gradle.
Không có APK trong mã nguồn; phải đợi GitHub Actions thành công.
