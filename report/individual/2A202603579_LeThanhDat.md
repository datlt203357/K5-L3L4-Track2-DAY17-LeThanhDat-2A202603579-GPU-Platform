# Báo cáo cá nhân · Lab 17

**Học viên:** Lê Thanh Đạt · **MSSV:** 2A202603579 · **Track 2 · Day 17**

**Repo bài làm:** [Lab 17 · GPU Platform](https://github.com/datlt203357/K5-L3L4-Track2-DAY17-LeThanhDat-2A202603579-GPU-Platform)

## 1. Mục tiêu và cách làm

Tôi bắt đầu bằng một bài đo ResNet-18 trên Colab để xem thời gian mất ở khâu chuẩn bị ảnh hay tính toán. Sau đó tôi về laptop chạy thử threads, processes và async, rồi so sánh hai cách thêm worker. Phần cuối dùng những kết quả đó để tính thử quy mô cho hệ thống phân loại ảnh kiện hàng tại 100 trạm.

## 2. S1 · Đo trên GPU

Bộ kết quả hiện có dùng Tesla T4 trên Colab. [STACK.md](../../submission/s1/STACK.md) mô tả phần cứng, driver và CUDA dựa trên [env.json](../../results/env.json). [Profile baseline](../../results/s1/profile_baseline_summary.json) ghi 6,31 ms chờ batch và 17,63 ms cho truyền dữ liệu cùng tính toán. [OPTIMISE.md](../../submission/s1/OPTIMISE.md) liên kết baseline và tám lượt tối ưu, kèm throughput, latency, loss và agreement.

Bản [export S1](../../results/s1.json) chọn [chlast](../../results/s1/bench_chlast.json). Kết quả ghi 22.418,42 ảnh/s, p95 9,38 ms mỗi batch, cold start 0,269 giây và agreement 99,90%. Đây là số đo benchmark theo batch. Khi ước tính độ trễ dịch vụ, cần tính thêm thời gian xếp hàng và gom batch.

Tôi đã đối chiếu các số trong báo cáo với JSON và xác nhận dùng `chlast` cho các phần sau. Hash của pipeline trong benchmark vẫn khác hash của file trên laptop. Tôi ghi rõ điểm này vì muốn chạy lại từng tag thì cần đúng notebook hoặc phiên bản code đã dùng khi đo.

## 3. S2 · Chạy song song và mô phỏng cụm

Tôi kiểm tra môi trường Windows, commit file dự đoán ở `f264f72`, rồi trực tiếp chạy matrix và demo spawn trước và sau khi sửa. Lần đầu process pool lỗi vì không pickle được lambda cục bộ, demo spawn gặp lỗi do tạo pool khi module được import, và phần async W3 chưa cài đặt. Sau khi áp dụng bản sửa có AI hỗ trợ, tôi chạy lại được matrix 12/12, đường scaling W1, sharding, hai policy autoscale và export S2.

- [Môi trường laptop](../../results/local.json) · [Dự đoán](../../submission/s2/predictions.yaml) · [Matrix](../../results/s2/matrix.json) · [Scaling W1](../../results/s2/scale_w1_processes.json) · [Phân tích S2](../../submission/s2/FINDINGS.md)
- [Shard](../../results/s2/shard.json) xử lý đúng một lần toàn bộ 6.000 kiện, imbalance khoảng 1,03×.
- [Mô phỏng CPU](../../results/s2/autoscale_cpu_sim.json) và [mô phỏng Queue](../../results/s2/autoscale_queue_sim.json) được chạy lại với cùng seed 1855 và cold start 0,269 giây từ `chlast`. Queue giảm p95 thời gian đợi từ 133 xuống 2 giây, đổi lại số worker-giây tăng từ 216 lên 325. [Bản export S2](../../results/s2.json)

Hai giây là thời gian đợi p95 của policy Queue trong mô phỏng này. Tôi dùng số đó để so hai policy trên cùng trace. Độ trễ thực tế của hệ thống phân loại ảnh còn tùy khâu nhận ảnh, gom batch và trả kết quả.

## 4. S3 · Thiết kế cho 100 trạm

[Thiết kế](../../submission/s3/DESIGN.md) và [design.yaml](../../submission/s3/design.yaml) giả định tải đỉnh 1.200 request/s, SLO p95 250 ms, sáu replica ingress và ba replica inference ở giờ đỉnh. Các giả định công suất và chi phí cần được xác minh qua thử tải. So sánh S2 được dùng để chọn tín hiệu hàng đợi và xem xét việc tăng replica trước giờ cao điểm.

Ba manifest thiết kế gồm [Deployment](../../submission/s3/manifests/inference-deployment.yaml), [Service](../../submission/s3/manifests/inference-service.yaml) và [PodDisruptionBudget](../../submission/s3/manifests/inference-disruption-budget.yaml). Image là ví dụ và hệ thống chưa triển khai lên cụm.

Sau khi thay nguồn S1 bằng số đo `chlast` và cập nhật kết quả autoscale, checker đạt **19/19**. Tôi vẫn giữ mức 600 request/s cho mỗi GPU làm giả định thiết kế, vì throughput của benchmark batch 256 chưa cho biết hệ thống sẽ chịu được bao nhiêu request dưới SLO 250 ms.

## 5. Khai báo sử dụng AI và xác nhận của học viên

Tôi trực tiếp làm việc trên Colab và laptop, đưa các file kết quả về repo và lưu commit dự đoán trước khi đo. Trên laptop, tôi đã chạy matrix, scaling, sharding và hai lượt autoscale ban đầu. Tôi dùng AI để đọc các lỗi spawn và pickle, gợi ý dự đoán, sửa code S2, soạn thiết kế S3 và biên tập tài liệu. AI cũng thao tác ở một lượt baseline khi thiết lập Colab, rồi hỗ trợ chạy lại hai mô phỏng và export S2 sau khi tôi chọn nguồn S1.

Tôi đã xác nhận dùng bộ kết quả đang lưu trong repo, chọn `chlast` làm nguồn S1 và dùng hai lượt mô phỏng seed 1855 làm nguồn S2 cho thiết kế. Tôi đã rà soát phần khai báo AI. Kết quả mô phỏng và các giả định thiết kế được ghi riêng, còn chênh lệch hash pipeline được ghi ở phần S1 để người đọc biết giới hạn khi tái lập.

## 6. Tài liệu tham khảo

- [Hướng dẫn lab và các checkpoint](../../CHECKPOINTS.md)
- [Hướng dẫn chạy song song và autoscale](../../docs/s2-cluster.md)
- [Rubric và phạm vi tự kiểm](../../RUBRIC.md)
- [NVIDIA Turing Compatibility Guide](https://docs.nvidia.com/cuda/turing-compatibility-guide/)
