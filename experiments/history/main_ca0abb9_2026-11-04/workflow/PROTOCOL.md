# 实验协议

本协议对齐本仓库 README、任务书及已发布的 `visa6-sorted20-official-reference-selection-v1`。改变采样、输入或评价网格时新建结果版本，保留旧结果。

## 数据、参考与开发

- 只使用 VisA 官方 `1cls` 划分。六类为 candle、capsules、cashew、chewinggum、fryum、pipe_fryum；十二类扩展单独报告。
- 每类正常训练图排序前 20 张固定为校准图，只评分和定阈值，不进入参考库、AE / 评分头训练、伪缺陷生成或压缩拟合。
- 排除这 20 张后按 `rest[seed*k:(seed+1)*k]` 抽取 k=1/2/4/8、seed=0/1/2。与正式结果一致，不改成随机或嵌套抽样覆盖原实验。
- 模板、官方、本地 DINO 与 B 变体复用相同文件。`runs.jsonl` 保存相对路径清单；`predictions.csv.gz` 保存完整精度图像分数。
- 已有 AE 固定 2000 步，8-shot / 全正常训练图，未声称开发集早停。新扩展从其余训练图预先划开发集，避开校准、参考、测试；不能把新开发划分说成旧实验已经采用。
- 测试标签只评价冻结配置和解释错误，不挑参数、种子或提示词。新增研究先写假设和开发选参规则。
- CLIP 用 MVTec 训练的 `9_12_4_multiscale_visa/epoch_15.pth` 评 VisA，披露来源，不把源训练条件当作 DINO few-shot 条件。

## 主方法与空间处理

- 当前主改进为 B：上游 `mask_ref_images=True` 筛选参考库前景。E 聚类 / coreset 是未完成的独立扩展，不能混称。
- 官方源码固定 `b9d1c2648e3a5247437d4d953d907a8f3d994457`；DINOv2 ViT-S/14、448 短边、八方向参考旋转、PCA 测试掩码、CPU FAISS normalized L2。上游与适配层的改动分开说明。
- 主线模板和 DINO 使用相同 bicubic 448 短边缩放及裁到 14 倍数。发布像素评价网格 **256×256**，异常图双线性、掩码最近邻。这是仓库实现选择，不是任务书规定尺寸。
- AE 为 256px、单 seed；CLIP 为 518px、0-shot、单 seed。两者单列扩展，不复制确定性结果伪造三 seed 标准差。
- 新多尺度、对齐、融合均独立命名、固定配置，关闭扩展能回到对应基准。

## 指标与阈值

- image AUROC：每类全部正常 / 缺陷测试图；pixel AUROC：包含正常图的全零掩码。逐类等权平均后跨 seed 报均值与样本标准差 `ddof=1`。
- 已发布矩阵包含 image AP。**pixel AP、AUPRO 完整补评尚未做**；代码提供 `--extra-metrics`，AUPRO 积分范围 FPR 0–0.30 并按 0.30 归一化。
- 指标使用原始浮点分数，不逐测试图归一化。丢图、重复、NaN/Inf、尺寸或地图对应错误需明确失败。
- image 阈值为 20 张校准图分数 95% 分位，`score > threshold` 判异常；像素显示阈值为校准像素 99% 分位。名义 5% FPR 不保证测试误报率。
- Demo 功能成功不代表缺陷检出成功，已记录的 candle FN 保留。

## 效率与证据

- 冻结特征缓存用于加速矩阵；独立 uncached benchmark 用于完整推理时间，分开报告。
- 发布测速为 4-shot / seed 0，六类每类前 10 张预解码测试图、2 warmup、CPU FAISS 8 线程，含特征提取、不含磁盘解码，不是全测试集平均。
- GPU 显存为 PyTorch allocator peak，CPU bank 大小单列。bank 缩小不等于 GPU 显存下降。
- 历史 `audit.json` 与环境快照、本次离线分数复算、完整 GPU 重跑是不同验证等级，交接区分。不要为更新叙述改动已有 35 个证据文件。

## 交付

CVPR 正文 6–8 页，不含参考文献；摘要末尾放真实 GitHub 链接；引用十篇推荐论文及全部实际来源。报告包含流程图、消融、指标、效率、五个真实困难例和限制。演示接受图片并给分数、OK/NG、热力图，录像与代表输出打包 `anomaly_demo.zip`。Git 里的静态图不代替最终录像。明确不做 ArXiv。
