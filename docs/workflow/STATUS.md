# 工作进度

核对日期 **2026-12-02**（第三次更新：PR #4、#5 已合并到 `main`，仓库已公开）。第一轮证据来自 `aa9b546`（[结果](../../experiments/visa6_userplan_2026-11-04/README.md)），第二轮来自 `00bb91a`（[结果](../../experiments/visa6_round2_2026-11-06/README.md)），第三轮来自 `9b9bccf`（[结果](../../experiments/visa6_round3_2026-11-13/README.md)），三轮都在同一台 RTX 4060 上运行；Part 1 敏感性实验（[结果](../../experiments/visa6_template_sensitivity_2026-11-13/README.md)，队友分支 `972b73c`，已合并）在另一台 Windows CPU 机器上运行；第三轮边界和判读以该结果目录为准。详细边界见 [证据核对](EVIDENCE.md)，运行方式见 [操作指南](../RUNBOOK_zh.md)。

**已完成**表示该研究范围有实际配置、结果和验收证据。**部分完成**表示已经有可复用代码或部分结果，但仍缺一个或多个交付验收项。**不做**表示团队已决定不纳入本项目。

| 步骤 | 状态 | 已有成果 | 剩余任务 |
| --- | --- | --- | --- |
| 01 | 已完成 | `requirements-lock.txt`；云端干净 Python 3.11 环境验证；4060 上新建 `fsad-clean` 环境（CUDA）复现通过，见 [demo_and_reproduction_2026-12](../../experiments/demo_and_reproduction_2026-12/README.md)；DINOv2 权重 SHA-256 一致 | — |
| 02 | 已完成 | [docs/literature.md](../literature.md)：十篇推荐论文及 VisA、SAM 的笔记，概念说明，贡献边界；[report/references.bib](../../report/references.bib) 24 条全部引用，并已对照 Crossref、PMLR、OpenReview、Semantic Scholar 核对（2026-12-02，改正三处） | — |
| 03 | 已完成 | `splits/visa/`、`splits/visa_extra/` 公开参考/校准名单；测试图名单固定在各归档的逐图预测里，由 `verify_all_archives.py` 校验；鲁棒性的正常开发图在第三轮预先固定 | — |
| 04 | 已完成 | 统一图像/像素评价；image AP、pixel AP、AUPRO@0.30 覆盖两轮全部运行 | 新扩展继续走公共入口 |
| 05 | 已完成 | 官方 AnomalyDINO 72 组 + 本地复现，image AUROC 一致 | 跨机器重新推理归 22 步 |
| 06 | 已完成 | ECC、不对齐 opening=3、ECC 接受检查、ORB 单应性各 72 组；配准接受/拒绝/失败计数；缩略图尺寸与 RGB/SSIM 权重敏感性 42 组（4-shot、seed 0，已写入报告） | 报告受 8 页限制只给汇总数字（ECC +6.77 pp 等），逐样本对比留在归档，不再写入报告 |
| 07 | 已完成 | 六类、4 个 shot、3 个 seed 的模板/官方/本地/主改进完整矩阵 | 主结果直接复用 |
| 08 | 已完成 | B 用参考特征拟合 PCA、筛选测试图前景，72 组负结果和成本 | — |
| 09 | 已完成（历史归档） | 六类 AE 12 组，位于 `experiments/history/main_ca0abb9_2026-11-04/` | 未写入报告（8 页篇幅取舍），结果只留在历史归档 |
| 10 | 已完成（历史归档） | 六类 AnomalyCLIP 6 组，0-shot/518px/n=1 | 未写入报告（8 页篇幅取舍），结果只留在历史归档 |
| 11 | 已完成 | A 的 448+672 融合、672 单尺度对照、多层 `layers=[8,11]` 各 72 组；聚合方式 max 消融 | 多层与多尺度的组合按第二轮预注册不做 |
| 12 | 已完成 | E：10% k-center（第二轮）及同预算随机对照；25/50% k-center与随机各72组；C0的100%直通检查；7种变体42组独立测速、预算曲线和成对CI | 见第三轮Conclusions；主预算固定10%，不依据测试结果另选比例 |
| 13–15 | 不做 | C 合成缺陷、D 文本/视觉融合、F 选择性预测：团队决定不做（2026-11-09） | F 的动机由第二轮 R1 校准分析在讨论中覆盖 |
| 16 | 已完成 | 新六类Part1/2/3共216组；新增78份参考/校准清单；六类、留出六类、十二类分开汇总及成对bootstrap | 见第三轮Conclusions；课程六类主表保留 |
| 17 | 已完成 | 五种固定测试扰动×三方法×72配置，共1080组；干净阈值不变、旋转同步掩码、正常开发图强度说明、配对差值及差中差CI | 见第三轮Conclusions；未做十二类鲁棒性或扰动调参 |
| 18 | 已完成 | 三轮聚合、成对 bootstrap、small-area 分析、独立测速、精度-延迟权衡；全部整合进报告（表由 `report/make_assets.py` 生成） | — |
| 19 | 已完成 | Gradio Demo；4060 上自动录制的 86 秒视频（四个固定案例，分数与归档一致）和 `anomaly_demo.zip`（视频、24 张代表性输出、索引和说明），见 [demo_and_reproduction_2026-12](../../experiments/demo_and_reproduction_2026-12/README.md) | — |
| 20 | 已完成 | few-shot 曲线、coreset 曲线、流程图（`report/fig/pipeline.pdf`，由脚本生成）、五个困难案例、FP/FN 面板、Demo 截图 | — |
| 21 | 部分完成 | [report/](../../report/README.md)：CVPR 模板初稿 `main.pdf`（正文到第 8 页），8 张表和 4 张图由 `report/make_assets.py` 从四个归档生成；正文数字已逐条对照归档核对（2026-12-02，改正两处）；作者信息已填；引用已核对；按外部审查修正图 1、图 3、公式 (4) 和缺失的 bootstrap 输入文件（2026-12-02） | 两位作者通读 |
| 22 | 已完成 | `verify_all_archives.py`（四个归档，兼容 Windows 换行）；依赖锁；`check_reproduction.py`；4060 干净环境复现 18 组与归档逐图完全一致；MIT 许可证 | — |
| 23 | 部分完成 | 交付清单 [SUBMISSION_zh.md](../SUBMISSION_zh.md)；`anomaly_demo.zip` 已生成；已合并到 `main`，仓库已公开 | Canvas 提交最终 PDF 和 zip；可选：GitHub Release 提供视频和 zip 下载 |

## 数量汇总

- 已完成：18 步（01、02、03、04、05、06、07、08、09、10、11、12、16、17、18、19、20、22）。
- 部分完成：2 步（21、23）。
- 进行中：0 步。
- 待开始：0 步。
- 不做：3 步（13、14、15）。

## 当前优先顺序

1. 报告：两位作者通读（21）。改动后重新编译，确认正文仍在第 8 页结束。
2. 可选：创建 GitHub Release，上传 `demo.mp4`、`anomaly_demo.zip` 和 `main.pdf`，README 加下载链接（23）。
3. 按 [SUBMISSION_zh.md](../SUBMISSION_zh.md) 在 Canvas 提交 PDF 和 zip（23）。项目明确不做 ArXiv。
