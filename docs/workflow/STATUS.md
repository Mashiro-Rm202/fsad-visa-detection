# 工作进度

核对日期 **2026-12-02**（第二次更新）。第一轮证据来自 `aa9b546`（[结果](../../experiments/visa6_userplan_2026-11-04/README.md)），第二轮来自 `00bb91a`（[结果](../../experiments/visa6_round2_2026-11-06/README.md)），第三轮来自 `9b9bccf`（[结果](../../experiments/visa6_round3_2026-11-13/README.md)），三轮都在同一台 RTX 4060 上运行；Part 1 敏感性实验（[结果](../../experiments/visa6_template_sensitivity_2026-11-13/README.md)，队友分支 `972b73c`，已合并）在另一台 Windows CPU 机器上运行；第三轮边界和判读以该结果目录为准。详细边界见 [证据核对](EVIDENCE.md)，运行方式见 [操作指南](../RUNBOOK_zh.md)。

**已完成**表示该研究范围有实际配置、结果和验收证据。**部分完成**表示已经有可复用代码或部分结果，但仍缺一个或多个交付验收项。**不做**表示团队已决定不纳入本项目。

| 步骤 | 状态 | 已有成果 | 剩余任务 |
| --- | --- | --- | --- |
| 01 | 部分完成 | WSL2 正式运行环境快照、权重指纹；`configs/local.env` 统一本机设置；`requirements-lock.txt` 锁定版本，并在云端干净的 Python 3.11 环境中验证（测试、归档校验、Part 1/3 CPU 运行、Demo 导出和 Demo 应用均通过；下载的 DINOv2 权重 SHA-256 与 4060 记录一致） | 4060 上用 CUDA 新建环境复现（[FINAL_4060_zh.md](../FINAL_4060_zh.md) 第 2–3 步） |
| 02 | 已完成 | [docs/literature.md](../literature.md)：十篇推荐论文及 VisA、SAM 的笔记，概念说明，贡献边界；[report/references.bib](../../report/references.bib) 24 条全部引用，并已对照 Crossref、PMLR、OpenReview、Semantic Scholar 核对（2026-12-02，改正三处） | — |
| 03 | 部分完成 | `splits/visa/` 已公开 78 份名单，1080 组运行与之对应；R1 的 100 张额外训练图与参考/校准无重叠 | 清单哈希、完整 train/test 数据清单；为 17 步鲁棒性预先固定正常开发图 |
| 04 | 已完成 | 统一图像/像素评价；image AP、pixel AP、AUPRO@0.30 覆盖两轮全部运行 | 新扩展继续走公共入口 |
| 05 | 已完成 | 官方 AnomalyDINO 72 组 + 本地复现，image AUROC 一致 | 跨机器重新推理归 22 步 |
| 06 | 已完成 | ECC、不对齐 opening=3、ECC 接受检查、ORB 单应性各 72 组；配准接受/拒绝/失败计数；缩略图尺寸与 RGB/SSIM 权重敏感性 42 组（4-shot、seed 0，已写入报告） | 报告里展示对齐帮助与损害的实际样本 |
| 07 | 已完成 | 六类、4 个 shot、3 个 seed 的模板/官方/本地/主改进完整矩阵 | 主结果直接复用 |
| 08 | 已完成 | B 用参考特征拟合 PCA、筛选测试图前景，72 组负结果和成本 | — |
| 09 | 已完成（历史归档） | 六类 AE 12 组，位于 `experiments/history/main_ca0abb9_2026-11-04/` | 报告单列训练条件 |
| 10 | 已完成（历史归档） | 六类 AnomalyCLIP 6 组，0-shot/518px/n=1 | 报告单列训练条件和输入尺寸 |
| 11 | 已完成 | A 的 448+672 融合、672 单尺度对照、多层 `layers=[8,11]` 各 72 组；聚合方式 max 消融 | 多层与多尺度的组合按第二轮预注册不做 |
| 12 | 已完成 | E：10% k-center（第二轮）及同预算随机对照；25/50% k-center与随机各72组；C0的100%直通检查；7种变体42组独立测速、预算曲线和成对CI | 见第三轮Conclusions；主预算固定10%，不依据测试结果另选比例 |
| 13–15 | 不做 | C 合成缺陷、D 文本/视觉融合、F 选择性预测：团队决定不做（2026-11-09） | F 的动机由第二轮 R1 校准分析在讨论中覆盖 |
| 16 | 已完成 | 新六类Part1/2/3共216组；新增78份参考/校准清单；六类、留出六类、十二类分开汇总及成对bootstrap | 见第三轮Conclusions；课程六类主表保留 |
| 17 | 已完成 | 五种固定测试扰动×三方法×72配置，共1080组；干净阈值不变、旋转同步掩码、正常开发图强度说明、配对差值及差中差CI | 见第三轮Conclusions；未做十二类鲁棒性或扰动调参 |
| 18 | 部分完成 | 两轮聚合、成对 bootstrap、small-area 分析、两次独立 cache-disabled 测速、精度-延迟权衡图 | 第三轮消融、成本表及CI已完成；将三轮证据整合进报告 |
| 19 | 部分完成 | Gradio（Part 1/2/3 三个预设）、阈值校准、代表性输出导出（已修复旧文件混入 zip 的问题）；`demo/record_demo.py` 自动录制四个固定案例并与归档分数核对；在合成数据上测试通过 | 在 4060 上运行并打包 `anomaly_demo.zip`（[FINAL_4060_zh.md](../FINAL_4060_zh.md) 第 4–6 步） |
| 20 | 部分完成 | few-shot 曲线、A 对照图、五个固定困难案例、30 个 FP/FN 面板 | 可编辑主流程图、报告排版 |
| 21 | 部分完成 | [report/](../../report/README.md)：CVPR 模板初稿 `main.pdf`（正文到第 8 页），8 张表和 4 张图由 `report/make_assets.py` 从四个归档生成；正文数字已逐条对照归档核对（2026-12-02，改正两处） | 作者信息；两位作者通读；核对引用；仓库公开后确认摘要里的链接 |
| 22 | 部分完成 | 四个归档的离线校验 `scripts/verify_all_archives.py`（哈希、运行矩阵、参考/校准名单、逐图重算 AUROC/AP、OK/NG、阈值）；依赖锁；复现比对脚本 `scripts/check_reproduction.py` | 4060 上的干净环境复现结果；许可证（需团队决定） |
| 23 | 部分完成 | 交付清单 [SUBMISSION_zh.md](../SUBMISSION_zh.md) | 最终 PDF、`anomaly_demo.zip`、仓库公开并合并到 `main` |

## 数量汇总

- 已完成：12 步（02、04、05、06、07、08、09、10、11、12、16、17）。
- 部分完成：8 步（01、03、18、19、20、21、22、23）。
- 进行中：0 步。
- 待开始：0 步。
- 不做：3 步（13、14、15）。

## 当前优先顺序

1. 4060：按 [FINAL_4060_zh.md](../FINAL_4060_zh.md) 完成干净环境复现、Demo 视频和 `anomaly_demo.zip`。
2. 报告：作者信息、两人通读。
3. 提交前：按 [SUBMISSION_zh.md](../SUBMISSION_zh.md) 逐项检查，合并到 `main`，仓库公开。项目明确不做 ArXiv。
