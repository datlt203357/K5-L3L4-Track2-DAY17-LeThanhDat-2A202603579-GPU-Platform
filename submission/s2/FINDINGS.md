# CP3–CP4 · Kết quả chạy song song và autoscale

## Matrix với tám worker

Dự đoán được lưu ở commit `f264f72` trước lượt matrix đầu tiên. Hash trong [matrix](../../results/s2/matrix.json) khớp [file dự đoán](predictions.yaml). Sau khi sửa lỗi khởi động và pickle, demo spawn chạy sạch và matrix chạy đủ **12/12 ô**.

Các giá trị dưới đây là hệ số tăng tốc so với chạy tuần tự. Mỗi ô ghi **dự đoán → thực đo**.

| Workload | Threads | Processes | Async |
|---|---:|---:|---:|
| W1 · Python thuần | 0,95× → 1,10× | 3,00× → 2,31× | 0,98× → 1,06× |
| W2 · SHA-256 | 4,00× → 4,50× | 2,50× → 3,06× | 0,98× → 0,96× |
| W3 · Socket I/O | 6,50× → 8,31× | 4,50× → 5,40× | 7,00× → 8,60× |

- **W1:** Threads và async quanh 1×. Vòng lặp Python giữ GIL, còn lời gọi trong coroutine không nhường điều khiển trong lúc tính. Processes chạy song song nhưng kết quả 2,31× thấp hơn dự đoán. Spawn và gửi việc sang process con có thể góp phần vào khoảng cách. Chênh lệch nhỏ quanh 1× cần các lượt lặp nếu muốn kết luận về hiệu ứng thực.
- **W2:** Threads đạt 4,50× và processes đạt 3,06×, đều cao hơn dự đoán. Việc SHA-256 nhả GIL khi băm các khối lớn giải thích vì sao nhiều threads tận dụng được nhiều lõi. Async gọi hàm băm đồng bộ nên không chồng được thời gian tính.
- **W3:** Cả ba chế độ nhanh hơn dự đoán. Threads và async chồng thời gian đợi socket với chi phí điều phối thấp. Processes cũng chồng được thời gian chờ nhưng phải khởi động pool. Kết quả trên 8× dựa trên thời gian chạy tuần tự đo được và có thể chịu ảnh hưởng của dao động thời gian đáp ứng.

## Scaling W1 và Amdahl

Từ [thí nghiệm scaling](../../results/s2/scale_w1_processes.json), dùng 1 process làm mốc cho riêng thí nghiệm này.

| Process | Thời gian (s) | Speed-up | Hiệu suất |
|---:|---:|---:|---:|
| 1 | 3,378 | 1,00× | 100% |
| 2 | 1,980 | 1,71× | 85% |
| 4 | 1,222 | 2,76× | 69% |
| 8 | 1,173 | 2,88× | 36% |

Fit bình phương tối thiểu cho `T(n)/T(1) = s + (1−s)/n` tại 2, 4 và 8 process cho **`s ≈ 0,204`**. Đây là phần tuần tự hiệu dụng theo mô hình, bao gồm tác động của thời gian khởi động và điều phối trong phép đo. Tăng từ bốn lên tám process chỉ rút ngắn khoảng **0,049 giây**.

## Sharding

[Kết quả shard](../../results/s2/shard.json) cho thấy **6.000/6.000 kiện** được xử lý đúng một lần. Số kiện theo rank là **1.525, 1.447, 1.481 và 1.547**, với **0 mất, 0 trùng**. Imbalance là `1.547 / (6.000 / 4) ≈ 1,031×`. Dùng toàn bộ mã kiện giúp phân tán các kiện từ kho đông tải. Hàm băm ổn định giúp mọi process đồng ý về rank của từng kiện.

## Autoscale theo CPU và theo hàng đợi

Tôi chạy lượt đầu với fixture 20 giây. Sau khi đo lại S1 trên Colab và chọn tag `t4_infer32`, tôi nhờ AI chạy lại cả hai policy trên cùng seed **1855** với cold start **0,203 giây** lấy từ [export S1](../../results/s1.json). Cả hai lượt mới đều phục vụ **1.716 yêu cầu**.

| Chỉ số | [CPU](../../results/s2/autoscale_cpu_sim.json) | [Queue](../../results/s2/autoscale_queue_sim.json) |
|---|---:|---:|
| p95 chờ | 133 s | 2 s |
| Tỷ lệ chờ quá SLO 2 s | 93,76% | 0% |
| Worker-giây | 216 | 325 |
| Tổng giây chờ vượt SLO | 109.099 | 0 |
| Chi phí mô phỏng | 22.035,8 | 325,0 |

Ở policy CPU, hàng đợi tăng mà số worker vẫn giữ nguyên vì workload chờ I/O dùng ít CPU. Policy Queue thêm worker khi thấy việc tồn đọng. Lượt Queue tốn thêm **109 worker-giây**, nhưng không có yêu cầu nào chờ quá 2 giây trong trace này. Theo công thức `worker-giây + 0,2 × tổng giây chờ vượt SLO`, chi phí mô phỏng giảm khoảng **98,5%**. [Bản export S2](../../results/s2.json)
