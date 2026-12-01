# CP2 · Phân tích tối ưu pipeline GPU

## Baseline và cách đọc số đo

[Môi trường Colab](../../results/env.json) và các benchmark đang lưu ghi cùng phiên Tesla T4. [Profile baseline](../../results/s1/profile_baseline_summary.json) ghi trung vị **6,31 ms chờ batch** và **17,63 ms truyền dữ liệu + tính toán**. Phần truyền và tính toán chiếm khoảng 74% tổng hai giá trị trung vị. Đây là căn cứ để ưu tiên khảo sát đường thực thi GPU, đồng thời vẫn kiểm tra tác động của chuẩn bị dữ liệu.

Bảng dưới đây trình bày giả thuyết theo tên tag và cấu hình ghi trong file đo. Các giả thuyết được diễn giải lại khi phân tích kết quả. Cần đối chiếu với mã hoặc các ô notebook đã chạy để xác nhận từng thay đổi.

| Tag | Thay đổi hoặc giả thuyết cần kiểm chứng | Train (ảnh/s) | Inference (ảnh/s) | p95/batch (ms) | Cold start (s) | Loss cuối epoch | Agreement |
|---|---|---:|---:|---:|---:|---:|---:|
| [baseline](../../results/s1/bench_baseline.json) | Batch train/infer 16, không có DataLoader worker phụ | 667,16 | 1.784,31 | 3,68 | 0,199 | 1,8652 | 100% |
| [nosync](../../results/s1/bench_nosync.json) | Giảm đồng bộ trong vòng train để bớt thời gian chờ GPU | 960,46 | 1.274,42 | 6,39 | 0,309 | 1,8956 | 100% |
| [gpuprep](../../results/s1/bench_gpuprep.json) | Chuyển một phần chuẩn bị ảnh sang GPU để giảm tải CPU | 1.100,04 | 4.044,70 | 3,77 | 0,208 | 1,8858 | 100% |
| [infer256](../../results/s1/bench_infer256.json) | Tăng batch inference từ 16 lên 256 để xử lý nhiều ảnh mỗi lượt gọi | 1.089,52 | 8.603,22 | 27,68 | 0,217 | 1,8140 | 100% |
| [amp](../../results/s1/bench_amp.json) | Thử mixed precision để tăng throughput inference | 1.034,72 | 16.439,13 | 11,92 | 0,403 | 1,9460 | 99,85% |
| [chlast](../../results/s1/bench_chlast.json) | Thử bố trí bộ nhớ channels-last cho convolution | 1.040,14 | 22.418,42 | 9,38 | 0,269 | 1,8270 | 99,90% |
| [train64](../../results/s1/bench_train64.json) | Tăng batch train từ 16 lên 64 để giảm số bước mỗi epoch | 3.233,41 | 21.118,85 | 8,29 | 0,325 | 1,6430 | 100% |
| [workers](../../results/s1/bench_workers.json) | Thêm hai DataLoader worker để chuẩn bị batch song song | 3.382,04 | 21.592,20 | 9,45 | 0,331 | 1,6430 | 100% |
| [compile](../../results/s1/bench_compile.json) | Thử biên dịch model để tăng hiệu năng sau khi chạy nóng | 3.412,67 | 22.296,76 | 8,64 | 24,818 | 1,6430 | 99,95% |

## Đánh đổi và tag xuất

- **Lượt không giúp inference.** Ở `nosync`, train tăng so với baseline nhưng inference giảm khoảng **28,6%**, đồng thời p95 tăng từ **3,68 lên 6,39 ms**. Thay đổi trong vòng train có thể giảm thời gian chờ khi huấn luyện. Số đo inference không chứng minh thay đổi đó làm đường inference chậm đi, vì chưa có phép lặp để tách dao động của phiên đo.
- **Batch lớn.** Từ `gpuprep` sang `infer256`, inference tăng từ **4.044,70 lên 8.603,22 ảnh/s** trong khi p95 mỗi batch tăng từ **3,77 lên 27,68 ms**. Kết quả phù hợp với đánh đổi khi tăng số ảnh mỗi batch. Độ trễ benchmark là của một batch, chưa bao gồm thời gian request chờ được gom batch trong dịch vụ.
- **Chi phí biên dịch.** So với `workers`, `compile` tăng inference khoảng **3,3%**, nhưng cold start tăng từ **0,331 lên 24,818 giây**. Chênh lệch này quan trọng nếu phải bổ sung replica để phản ứng với tải đột ngột.
- **Tag đã xuất là `chlast`.** [s1.json](../../results/s1.json) trỏ đúng file benchmark `chlast`. Tag này có inference cao nhất trong bộ file hiện tại, khoảng **12,56×** baseline, với agreement **99,90%**, p95 **9,38 ms/batch** và cold start **0,269 giây**. Lựa chọn ưu tiên throughput inference và thời gian khởi động thấp hơn lượt `compile`.

## Khả năng tái lập

Tôi đã rà soát bộ kết quả và xác nhận dùng `chlast` làm đầu vào cho S2 và S3. Chín file benchmark ghi cùng fingerprint T4 và hash pipeline `7b89a16cefbc4845`. Bản `lab/s1/pipeline.py` hiện lưu trên laptop có hash `39106c29a962b173`. Tôi xác nhận số dùng trong báo cáo khớp với các file JSON. Để tái lập từng lượt cần có notebook hoặc bản code tương ứng với lúc đo.
