# LogiX-VN · Phân loại ảnh kiện hàng ở 100 trạm

Tôi dùng kết quả đo trên Colab và mô phỏng S2 để chọn cách scale. Tải, công suất phục vụ và đơn giá vẫn là giả định để tính quy mô ban đầu.

## 1. Ứng dụng và tải

Camera tại mỗi trạm gửi một ảnh trên mỗi yêu cầu. Dịch vụ trả về loại kiện để hệ thống trạm chọn luồng phân loại. Thiết kế tăng từ một lên 100 trạm. Với 3 ảnh/s trung bình và 12 ảnh/s khi cả ca đồng loạt tăng tải, tổng tải giả định là 300 req/s trung bình và 1.200 req/s ở đỉnh, tỷ lệ 4×. SLO là p95 đầu cuối ≤ 250 ms ở tải thiết kế. Theo dõi tỷ lệ từ chối và chuyển tuyến thủ công riêng để việc loại bớt tải hiện rõ trong chỉ số vận hành.

## 2. Nút thắt và bằng chứng

Ingress tốn CPU để kiểm tra và giải mã ảnh. Phần phân loại bằng ResNet-18 chạy trên GPU. Với tag `t4_infer32`, [benchmark T4](../../results/s1/bench_t4_infer32.json) đạt **2.374,27 ảnh/s** ở batch 32, p95 **4,18 ms/batch** và cold start **0,203 giây**. Dịch vụ nhận một ảnh trên mỗi request. Tôi tạm tính **600 req/s/GPU** để chừa chỗ cho batch nhỏ, xếp hàng và chi phí phục vụ. Công suất này cần được đo lại với luồng ảnh của các trạm. [Export S1](../../results/s1.json)

Hai lượt mô phỏng S2 dùng cold start **0,203 giây** từ `t4_infer32` và cùng seed **1855**. Policy theo hàng đợi giảm p95 chờ từ **133 xuống 2 giây** và dùng **325 worker-giây** so với **216** của policy CPU. Tôi chọn hàng đợi làm tín hiệu scale vì nó phản ánh lượng việc đang chờ trong lúc CPU còn thấp. SLO 250 ms của dịch vụ cần được kiểm tra bằng phép thử đầu cuối riêng. [Kết quả S2](../../results/s2.json)

## 3. Sizing

Mọi request hợp lệ đi qua cả hai tầng. Số replica là `ceil(tải tầng / (X × 0,70))`. Với Little, dùng thời gian lưu trung bình giả định ở tải đỉnh, tính bằng giây.

| Tầng | X giả định | Replica tối thiểu / đỉnh | W trung bình | L tại đỉnh |
|---|---:|---:|---:|---:|
| Ingress CPU | 300 req/s | 2 / 6 | 0,015 s | 18 |
| Inference T4 | 600 req/s | 2 / 3 | 0,100 s | 120 |

Ở tải đỉnh, `λ × T_cold` cho khoảng **6.000 request** trong 5 giây khởi động ingress giả định và **243 request** trong 0,203 giây cold start đo được của inference. Nếu hai T4 đang Ready, công suất ở mức sử dụng mục tiêu là 840 req/s, nên khoảng **73 request** sẽ đến vượt công suất mục tiêu trong 0,203 giây đó. Thời gian pod thực sự Ready còn phụ thuộc vào cấp node, kéo image và khởi động container. Vì vậy tôi vẫn cấp replica trước ca và giới hạn thời gian chờ của hàng đợi.

## 4. Kiến trúc và scale

```mermaid
flowchart LR
  C[Camera trạm] --> I[Ingress CPU]
  I --> Q[Hàng đợi có deadline]
  Q --> S[Service inference]
  S --> G[ResNet-18 trên T4]
  G --> I
  I --> C
```

Ingress xác thực và giới hạn kích thước ảnh, rồi đặt deadline cho request. Ingress scale theo CPU và đặt trước sáu replica trước ca cao điểm. Tầng GPU chạy batch động với giới hạn thời gian gom batch. Controller của tầng GPU nhìn độ sâu và tuổi của hàng đợi, giữ sàn hai replica và có thể nâng lên ba. Trước ca dự kiến, yêu cầu ba replica sớm hơn ít nhất cold start cộng thời gian cấp node. Với burst ngoài lịch, bỏ request hết deadline và yêu cầu trạm chuyển sang luồng kiểm thủ công khi quá tải.

Phân bổ mục tiêu p95 để thử tải là 25 ms ingress, 60 ms chờ hàng đợi, 140 ms inference kể cả gom batch và 25 ms mạng cùng trả kết quả. Sau khi triển khai, đo p95 đầu cuối trực tiếp. Các p95 riêng chỉ dùng để tìm phần vượt ngân sách.

## 5. GPU

Dùng một Tesla T4 dành riêng cho mỗi replica, hai GPU ở mức tối thiểu và ba GPU ở đỉnh. Dành riêng GPU giúp dễ kiểm tra độ trễ dưới tải và tránh ảnh hưởng từ workload cùng GPU. Thiết kế giả định một nhóm vận hành. Nếu dùng chung cluster với nhóm khác, đặt quota theo namespace và giữ một GPU trống cho rolling update hoặc thay thế node. GPU dự phòng được tính riêng nếu phải cấp phát liên tục.

## 6. Manifest

- [Deployment](manifests/inference-deployment.yaml) khai báo hai replica ban đầu và một GPU nguyên trên mỗi pod. Image là tên minh họa. Image thật phải chứa model đã định phiên bản và trả HTTP 200 ở `/readyz` chỉ sau khi tải model và chạy warmup CUDA thành công.
- [Service](manifests/inference-service.yaml) định tuyến nội bộ đến các pod Ready.
- [PodDisruptionBudget](manifests/inference-disruption-budget.yaml) giữ hai pod sẵn sàng khi có eviction tự nguyện. Khi muốn bảo trì node lúc đang có hai pod, tăng lên ba pod trước.

Cụm cần NVIDIA device plugin, node T4 có label `accelerator: nvidia-tesla-t4`, GPU trống để rollout và controller đọc metric hàng đợi của ingress. Ba manifest tập trung vào tầng inference. Controller, tầng ingress và registry image là các thành phần cần chuẩn bị khi triển khai.

## 7. Khi hệ thống gặp sự cố

| Sự cố | Phát hiện | Phản ứng |
|---|---|---|
| Nhiều trạm đồng thời gửi lại ảnh sau mất mạng | Tuổi yêu cầu cũ nhất tăng và từ chối tăng theo trạm | Giới hạn theo trạm, thêm jitter cho retry và chuyển tuyến thủ công khi hết deadline. |
| Pod mới tải model hoặc warmup CUDA thất bại | Startup probe lỗi hoặc rollout dừng tiến triển | Giữ pod cũ phục vụ, kiểm tra log khởi động rồi quay lui về image đã kiểm chứng. |
| Một camera gửi ảnh mờ liên tục | Tỷ lệ ảnh mờ và confidence thấp tăng theo camera | Chuyển kiện của camera đó sang kiểm tra thủ công và hiệu chỉnh camera. |
| Mất một GPU ngay giờ đỉnh | Số pod Ready giảm, tuổi hàng đợi tăng | Khởi động pod thay thế trên node dự phòng, giới hạn tải và ưu tiên theo deadline trong thời gian chờ. |

## 8. Chi phí

Giả định 0,60 USD/GPU-giờ để tính kịch bản, chưa gồm CPU, storage, mạng và reserve. Hai GPU cả ngày dùng 48 GPU-giờ (28,80 USD). Ba GPU cả ngày dùng 72 GPU-giờ (43,20 USD). Nếu giữ ba GPU trong 2 giờ và hai GPU trong 22 giờ thì dùng 50 GPU-giờ (30 USD). 300 req/s trung bình tương đương 25,92 triệu request/ngày, nên phần GPU của kịch bản là khoảng **0,00116 USD/1.000 request** nếu xử lý toàn bộ tải.

Một phương án rẻ hơn là giữ một T4 trong giờ thấp điểm khi tải dưới 420 req/s, rồi cấp ba T4 trước ca. Ví dụ, nếu tải ngoài 2 giờ cao điểm cho phép, kịch bản dùng 28 GPU-giờ (16,80 USD). Đổi lại, ngoài giờ cao điểm mất GPU duy nhất sẽ ngừng inference cho tới khi pod thay thế Ready. Chỉ chọn cách này nếu vận hành chấp nhận chuyển tuyến thủ công trong thời gian đó.
