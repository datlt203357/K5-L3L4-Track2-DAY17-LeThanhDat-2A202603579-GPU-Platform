# CP2 · Phân tích tối ưu pipeline GPU

[Profile baseline](../../results/s1/profile_baseline_summary.json) trên Tesla T4 ghi trung vị **6,13 ms chờ batch** và **17,70 ms truyền dữ liệu cùng tính toán**. Tôi thử tăng batch vì phần truyền và tính toán chiếm phần lớn thời gian đo được. Tôi cũng thử thêm worker để xem việc chuẩn bị batch song song có ích trong phiên Colab này không.

Mỗi lượt bắt đầu lại từ cấu hình baseline, với batch train và inference bằng 16 và không có DataLoader worker phụ. Tôi thay một thông số, đo, rồi lưu mã nguồn theo tag.

| Tag | Thay đổi | Train (ảnh/s) | Inference (ảnh/s) | p95 mỗi batch (ms) | Cold start (s) | Loss cuối epoch |
|---|---|---:|---:|---:|---:|---:|
| [baseline](../../results/s1/bench_baseline.json) | Mốc so sánh | 762,01 | 1.834,83 | 3,65 | 0,192 | 1,9264 |
| [t4_infer32](../../results/s1/bench_t4_infer32.json) | Batch inference 16 → 32 | 766,54 | 2.374,27 | 4,18 | 0,203 | 1,8448 |
| [t4_train32](../../results/s1/bench_t4_train32.json) | Batch train 16 → 32 | 1.183,70 | 1.745,42 | 4,49 | 0,291 | 1,7355 |
| [t4_workers2](../../results/s1/bench_t4_workers2.json) | DataLoader worker 0 → 2 | 765,32 | 1.236,68 | 13,40 | 0,306 | 1,8595 |
| [t4_infer64](../../results/s1/bench_t4_infer64.json) | Batch inference 16 → 64 | 822,67 | 1.818,56 | 7,76 | 0,308 | 1,8870 |

Cả năm lượt đều chạy trên GPU và có agreement 100% với bản tham chiếu.

- **Batch inference 32** tăng throughput khoảng 29% so với baseline, đổi lại p95 mỗi batch tăng khoảng 0,53 ms. Tôi chọn lượt này khi ưu tiên throughput inference.
- **Batch train 32** tăng tốc huấn luyện khoảng 55% và có loss cuối epoch thấp nhất trong các lượt đo. Số bước cập nhật mỗi epoch thay đổi theo batch, nên tôi dùng kết quả này để so hiệu năng của một epoch.
- **Hai DataLoader worker** là thử nghiệm không hiệu quả trong lượt này. Tốc độ train gần như giữ nguyên, còn inference giảm khoảng 33%. Chi phí khởi động, điều phối và đọc batch qua worker là các khả năng cần đo riêng.
- **Batch inference 64** cho throughput gần baseline nhưng p95 mỗi batch hơn gấp đôi. Với các số đo này, tôi giữ batch 32.

[Export S1](../../results/s1.json) trỏ đến `t4_infer32`. Mã nguồn của baseline và từng lượt nằm trong `cp2_pipeline_versions/`. SHA-256 của từng bản khớp hash ghi trong benchmark. [Pipeline trong repo](../../lab/s1/pipeline.py) khớp bản [t4_infer32](../../cp2_pipeline_versions/pipeline_t4_infer32.py).
