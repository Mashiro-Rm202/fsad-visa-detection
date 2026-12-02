# 报告初稿与文献列表（02、21，含 20 的流程图）

状态：部分完成（初稿可编译；待作者审阅和引用核对）
完成日期：2026-11-13
执行者：Claude（分支 `claude/nice-dirac-z091c9`，未合并到 `main`）

## 输入与实现
- 依据：`docs/project_brief.pdf` 第 2 节的内容要求；三轮结果归档（第一轮 `aa9b546`、第二轮 `00bb91a`、第三轮 `9b9bccf`）。
- `report/`：官方 CVPR 模板（`cvpr.sty`、`ieeenat_fullname.bst` 未改动），`main.tex` 和 `sec/` 下六个部分，`references.bib` 24 条。
- `report/make_assets.py`：从三轮归档生成全部 7 张表和 4 张图（流程图、few-shot 曲线、coreset 预算曲线、五个困难样例）。表里没有手填的数字。
- `report/data/bootstrap_672_vs_448.csv`：新增一项成对 bootstrap（仅 672 对 448），用同一脚本、同一种子从已发布预测算出：+0.28，95% CI [−0.37, +0.93]。
- `docs/literature.md`：十篇推荐论文及 VisA、SAM 的笔记，概念说明，贡献边界，需要核对的字段。

## 复现
```bash
python report/make_assets.py
cd report && latexmk -pdf main.tex
```
不需要 GPU、数据或权重。

## 输出与验收
- `report/main.pdf`：共 9 页，正文在第 8 页结束，参考文献从第 8 页开始；任务书要求正文 6–8 页（不含参考文献）。编译无错误、无未定义引用、无溢出。
- 任务书要求的内容都已覆盖：摘要末尾有仓库链接；相关工作引用了推荐列表全部 10 篇以及 VisA、SAM；方法部分有流程图；实验部分有主表（逐类别、逐 shot、均值 ± 标准差）、效率、消融、五个困难样例和失败分类；结论有局限和后续方向。
- 正文引用的数字都对照生成的表格和归档的 bootstrap 文件核对过。

## 未完成事项
- 作者姓名顺序、单位、邮箱（`main.tex` 里有 TODO 注释）。
- 引用元数据没有逐条对照出版方页面，尤其是 MVTec AD 2 的期刊信息。
- 文字是初稿，两位作者还没有审阅。
- 报告没有引用 AnomalyDINO 原论文的数值做对照（没有核对过原文表格）。
- Demo 截图未加入（等录像完成）。

## 下一步
- 作者通读并修改 `report/sec/*.tex`；按 `docs/literature.md` 第 3 节核对引用。
- 之后是 19（Demo 录像和 ZIP）、22（复现整理）、23（打包）。
