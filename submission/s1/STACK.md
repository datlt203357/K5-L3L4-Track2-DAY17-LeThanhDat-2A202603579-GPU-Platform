# Môi trường GPU của baseline S1

Chuỗi dưới đây được đối chiếu với [env.json](../../results/env.json) và [benchmark baseline](../../results/s1/bench_baseline.json) trong cùng phiên Colab.

| Tầng | Môi trường đã ghi nhận |
|---|---|
| Phần cứng | NVIDIA Tesla T4, 15.360 MiB VRAM theo `nvidia-smi`, compute capability 7.5 (`sm_75`) |
| Hệ điều hành và driver | Linux x86-64, NVIDIA driver 580.82.07. Driver cung cấp giao tiếp giữa phần mềm CUDA và GPU. |
| CUDA runtime và thư viện | PyTorch ghi CUDA 13.0 và mã phiên bản cuDNN `92800`. Runtime điều phối việc cấp phát, sao chép dữ liệu và chạy kernel. cuDNN cung cấp các phép tính phục vụ mô hình học sâu. |
| Framework | Python 3.13.16, PyTorch `2.14.1+cu130` và `cuda_available: true`. Benchmark dùng PyTorch để chạy ResNet-18. |

## Nếu driver quá cũ cho wheel PyTorch

Nếu driver thực sự thấp hơn mức runtime trong wheel hỗ trợ, khi khởi tạo CUDA có thể gặp lỗi như `cudaErrorInsufficientDriver`, hoặc PyTorch báo driver NVIDIA quá cũ và không dùng được CUDA. Đây là điểm tương thích giữa CUDA runtime của wheel và driver máy chủ. [NVIDIA CUDA Best Practices Guide](https://docs.nvidia.com/cuda/archive/11.5.1/cuda-c-best-practices-guide/index.html)

## Nếu image chỉ có kernel cho sm_90

Tesla T4 dùng `sm_75`. Nếu image chỉ có cubin `sm_90` và thiếu kernel hoặc PTX phù hợp với T4, lúc gọi kernel có thể gặp lỗi `no kernel image is available for execution on the device`. Để chạy trên T4, image cần chứa mã CUDA tương thích với `sm_75`. [NVIDIA Turing Compatibility Guide](https://docs.nvidia.com/cuda/turing-compatibility-guide/)
