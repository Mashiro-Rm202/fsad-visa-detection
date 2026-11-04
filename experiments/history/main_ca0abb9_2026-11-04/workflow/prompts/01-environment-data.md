# 01 环境、数据与来源核验

前置：无。先读 [交接约定](../CONVENTIONS.md)、[实验协议](../PROTOCOL.md)、[进度表](../STATUS.md) 和 [证据](../EVIDENCE.md)。

## 已有成果与接续点

WSL2 正式运行环境见发布的 environment.json，官方源码版本 / 哈希见 configs/official_sources.json。已有数据审计，Windows CUDA 环境也已保留；依赖未锁版本、干净安装尚未验证。

## 工作提示词

1. 核验当前 Python、torch/torchvision、CUDA、FAISS、OpenCV，明确本机环境与历史 WSL 环境的区别。
2. 复用 `scripts/prepare_visa.py`，核对原始 VisA 的官方 CSV，输出 `test/anomaly`、`ground_truth/anomaly/*_mask.png`；旧 `test/bad` 数据保留原样，需要兼容时用显式新输出目录。
3. 固定官方 AnomalyDINO 到 `b9d1c2648e3a5247437d4d953d907a8f3d994457`；按 README 恢复 third_party 源码，验证配置中的哈希。数据和权重保存出处、大小、SHA-256，依赖输出可重建约束。
4. 检查完整十二类数据与掩码，但不要把数据已准备写成十二类实验已完成。复用本机图片，不重复下载。
5. 记录新环境最小正常 / 异常图片 GPU 推理和干净安装覆盖范围。未提供 CLIP / AE 权重的机器单独列资源缺口。

## 交付与验收

交付环境约束、来源 / 数据核验说明和 handoffs/01.md；数据数目、掩码及两图最小推理有真实证据，路径可配置。已有 WSL 实验无需重复跑。
