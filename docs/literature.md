# 文献笔记与引用核对（工作流第 02 步）

报告的引用库是 [`report/references.bib`](../report/references.bib)。前 12 条是任务书（`docs/project_brief.pdf` 第 4 节和参考文献）列出的论文；任务书要求“相关工作至少引用推荐阅读列表的全部论文”，即第 1–10 条，报告已全部引用。其余条目是项目里实际用到或讨论到的组件。

> **已核对（2026-12-02）**：24 条全部对照了权威来源——Crossref 的 DOI 记录（会议论文、期刊、LNCS 章节、书）、PMLR 页面（CLIP）、OpenReview 和 Semantic Scholar（ICLR、TMLR 论文）。改正了三处，见第 3 节。

## 1. 推荐阅读列表（必须引用）

| # | BibTeX key | 论文 | 一句话说明 | 在本项目中的作用 | 已核对 |
|---|---|---|---|---|---|
| 1 | `bergmann2019mvtec` | MVTec AD，CVPR 2019 | 第一个带像素级标注的工业异常检测基准，15 个类别，只用正常图训练 | 问题设定的来源；本项目不使用该数据集 | ☑ |
| 2 | `defard2021padim` | PaDiM，ICPR Workshops 2021 | 对每个 patch 位置的预训练 CNN 特征拟合高斯分布，用马氏距离打分 | 相关工作：按位置建模，要求物体对齐 | ☑ |
| 3 | `roth2022patchcore` | PatchCore，CVPR 2022 | 把正常 patch 特征存进 memory bank，用最近邻距离打分，并用 greedy k-center coreset 压缩 | E 方向（coreset）的方法来源 | ☑ |
| 4 | `zavrtanik2021draem` | DRÆM，ICCV 2021 | 在正常图上合成异常，联合训练重建网络和分割网络 | 相关工作：合成缺陷路线（对应 C 方向，本项目不做） | ☑ |
| 5 | `li2021cutpaste` | CutPaste，CVPR 2021 | 把图像块剪下来贴到别处作为伪异常，做自监督分类 | 同上 | ☑ |
| 6 | `oquab2024dinov2` | DINOv2，TMLR 2024 | 自监督训练的 ViT，patch 特征不用微调就能用于稠密任务 | Part 2、Part 3 的骨干网络（ViT-S/14，冻结） | ☑ |
| 7 | `zhou2024anomalyclip` | AnomalyCLIP，ICLR 2024 | 学习与物体无关的“正常/异常”文本提示，零样本迁移 | 相关工作；可选扩展，历史结果在 `experiments/history/` | ☑ |
| 8 | `damm2025anomalydino` | AnomalyDINO，WACV 2025 | DINOv2 patch 特征 + 少量参考图的 memory bank + 最近邻，无需训练 | **Part 2 复现的方法**，Part 3 在它上面改进 | ☑ |
| 9 | `batzner2024efficientad` | EfficientAD，WACV 2024 | 蒸馏出的小型 patch 描述网络 + 师生结构 + 自编码器，毫秒级延迟 | 相关工作：效率方向 | ☑ |
| 10 | `hecklerkram2026mvtecad2` | MVTec AD 2，IJCV 2026（按任务书） | 更难的场景：透明或重叠物体、测试时光照变化等 | 相关工作：分布偏移，是鲁棒性和阈值分析的动机 | ☑ |

任务书参考文献中的另外两条：

| # | BibTeX key | 论文 | 作用 | 已核对 |
|---|---|---|---|---|
| 11 | `zou2022visa` | SPot-the-Difference（VisA 数据集），ECCV 2022 | **本项目使用的数据集**和官方 1cls 划分 | ☑ |
| 12 | `kirillov2023sam` | Segment Anything，ICCV 2023 | 相关工作：可以替代 PCA 做前景分割（本项目没有使用） | ☑ |

## 2. 实际用到或讨论到的组件

| BibTeX key | 内容 | 在报告里的位置 | 已核对 |
|---|---|---|---|
| `wang2004ssim` | SSIM | Part 1 的差分图 | ☑ |
| `evangelidis2008ecc` | ECC 图像配准 | Part 1 的配准 | ☑ |
| `rublee2011orb` | ORB 特征 | Part 1 的配准对照（第二轮） | ☑ |
| `radford2021clip` | CLIP | 相关工作 | ☑ |
| `jeong2023winclip` | WinCLIP | 相关工作 | ☑ |
| `dosovitskiy2021vit` | ViT | 相关工作 | ☑ |
| `sener2018coreset` | k-center coreset | E 方向的选择算法 | ☑ |
| `bergmann2020uninformed` | AUPRO 指标的出处 | 指标定义 | ☑ |
| `hendrycks2019corruptions` | 常见扰动基准 | 鲁棒性扰动类型的依据 | ☑ |
| `efron1993bootstrap` | bootstrap | 显著性检验 | ☑ |
| `vovk2005conformal` | conformal prediction | 结论里的后续方向 | ☑ |
| `johnson2021faiss` | FAISS | 官方 AnomalyDINO 的近邻搜索；**目前正文没有引用**，写实现细节时可以加上 | ☑ |

## 3. 核对结果（2026-12-02）

改正的三处：
- **PaDiM**：第三作者是 Angélique Loesch（原来少了重音）。
- **Hendrycks & Dietterich**：第二作者写作 Thomas G. Dietterich。
- **MVTec AD 2**：确认发表在 IJCV 2026，第 134 卷第 4 期，DOI 10.1007/s11263-026-02743-0，作者 Heckler-Kram、Neudeck、Scheler、König、Steger，与原条目一致；补上卷号和期号。

确认无误的要点：
- MVTec AD：CVPR 2019，pp. 9584–9592。另有期刊版 Bergmann、Batzner、Fauser、Sattlegger、Steger，*The MVTec Anomaly Detection Dataset*，IJCV 129(4):1038–1059，2021。AUPRO 目前引用的是 CVPR 2020 的 Uninformed Students（pp. 4182–4191，AUPRO 的出处），不需要换。
- PaDiM：Pattern Recognition. ICPR International Workshops and Challenges，LNCS，2021，pp. 475–489，DOI 10.1007/978-3-030-68799-1_35。LNCS 卷号在可访问的记录里没有给出，条目里不写卷号。
- VisA：ECCV 2022，LNCS，pp. 392–408，DOI 10.1007/978-3-031-20056-4_23。
- DINOv2（TMLR）、Segment Anything（ICCV 2023）、CLIP（ICML 2021，PMLR 139:8748–8763）、ViT（ICLR 2021）：前十位作者的顺序和拼写都与来源一致。
- AnomalyDINO（WACV 2025，pp. 1319–1329）、EfficientAD（WACV 2024）、PatchCore（CVPR 2022）、DRÆM（ICCV 2021）、CutPaste（CVPR 2021）、WinCLIP（CVPR 2023）、AnomalyCLIP（ICLR 2024）、SSIM、ECC、ORB、FAISS、coreset（ICLR 2018）、Efron & Tibshirani（1993）、Vovk 等（Springer 2005，第一版）：作者、会议或期刊、年份均正确。
- 条目统一不写页码和 DOI（CVPR 模板不要求）；如需补充，以上数据可直接使用。
- **AnomalyDINO 原论文在 VisA 上的数字**：报告里没有引用原论文的数值做比较。如果要加，请从原文表格抄录，并注明两点差别：我们留出了 20 张校准图，参考图的选法也不同。

## 4. 概念说明（写报告和答辩时用）

- **只用正常图建模**：缺陷稀少而且种类不可预知，所以只学习“正常是什么样”，偏离正常的就是异常。
- **few-shot 与 zero-shot**：few-shot 指每个产品只给 1–8 张正常参考图（AnomalyDINO）；zero-shot 指一张该产品的图都不给，靠文本提示判断（AnomalyCLIP）。
- **patch 与 memory bank**：ViT 把图像切成 14×14 像素的小块，每块输出一个特征向量。所有参考图的 patch 特征放在一起就是 memory bank。
- **最近邻打分**：测试图的每个 patch 在 memory bank 里找最相似的正常 patch，距离越大越可疑。所有 patch 的距离拼成热力图。
- **图像分数**：把最大的 1% patch 距离取平均，得到整张图的一个分数。
- **AUROC**：把所有图（或像素）按分数排序，正常和异常分得越开越接近 100%。它不依赖阈值。
- **AUPRO**：按每个缺陷区域被覆盖的比例来算，小缺陷和大缺陷同等重要；只统计误报率不超过 0.30 的部分。
- **阈值、FPR、FNR**：实际使用时必须给出 OK/NG。阈值取 20 张校准图分数的第 95 百分位。FPR 是正常图被判为 NG 的比例（误报），FNR 是缺陷图被判为 OK 的比例（漏检）。
- **成对 bootstrap**：反复对测试图做有放回抽样，每次两种方法用同一批图，得到差值的分布，从中取 95% 区间。区间不包含 0 才算显著。

## 5. 贡献边界（报告里要分清）

- **引用的工作**：DINOv2 骨干、AnomalyDINO 方法、PatchCore 的 coreset 选择、SSIM、ECC。
- **复现**：官方 AnomalyDINO 代码（提交 `b9d1c26`）的输出用我们的评测代码重新评测；另有我们自己的重新实现，72 个配置的图像 AUROC 与官方完全一致。
- **我们的改进（Part 3）**：448+672 双分辨率、各自建 memory bank、在分数和热力图层面融合。
- **对照，不是贡献**：B 方向的参考图 PCA 掩码（负结果）、多层特征、max 聚合、随机下采样。PCA 掩码本身是 AnomalyDINO 已有的做法，不要写成我们的发明。
