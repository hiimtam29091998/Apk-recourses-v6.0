# Nhật ký thay đổi v7.3

- BOSS: sửa ngưỡng nhận thưởng từ 2G xuống 1,2G và loại khoản thưởng nền 6.000 tại 2G; 2G=6.000, 6,12G=15.000.
- HUNTER TASK: thêm +5.000 bạc cuối mỗi ngày diễn ra Thợ săn, không tính vào hạn mức đổi bạc; có ngày bỏ lỡ hoặc tắt dự báo nhiệm vụ.
- HUNTER CYCLE: chọn vị trí kỳ 1–5 của Thợ săn đầu tiên trong dự báo; hai kỳ 4 và 5 thêm phí 40.000/kỳ, chỉ ghi nhận hoàn thành cốt lõi khi đã chi phí này; không trả lại khoản phí đã nộp trước khi chốt.
- MILP: kiểm tra bạc có thể chi *trước khi* nhận nhiệm vụ cuối ngày, đưa phí Hunter vào ràng buộc thời điểm, sổ giao dịch ghi rõ nguồn thu và chi.
- USER INTERFACE: 4 ngôn ngữ cho ô nhập mới, cảnh báo thứ tự kỳ, chỉ tiêu bạc Hunter và báo cáo chi tiết.
- EXPORT: Excel/CSV và in PDF có thu nhập nhiệm vụ, chi phí phát sinh và vị trí kỳ Hunter.
- BUILD: Android Gradle versionName 7.3.0, kiểm thử boss/Hunter trong CI, HiGHS WASM đóng gói tại bước build.
