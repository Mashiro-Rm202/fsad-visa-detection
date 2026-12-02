# 提交清单

按任务书第 2 节（`docs/project_brief.pdf`）整理。Canvas 上只交 PDF 报告和 `anomaly_demo.zip`，代码以公开 GitHub 仓库的形式提交，不要把源代码文件传到 Canvas。

## 1. 交付物

| 交付物 | 任务书要求 | 位置 | 状态 |
|---|---|---|---|
| PDF 报告 | CVPR 模板，正文 6–8 页（不含参考文献）；摘要末尾放公开仓库链接；相关工作引用推荐阅读列表的全部论文；方法有流程图；实验有表格、定性对比、消融和失败案例分类；结论写局限和后续方向 | `report/main.pdf`（源文件 `report/`） | 正文到第 8 页；作者信息已填，引用已核对，外部审查的图文问题已修正；待两位作者通读 |
| 公开 GitHub 仓库 | README 写清依赖、数据准备、模型权重、训练和评测命令、代表性结果 | `README.md` | 已合并到 `main`，仓库已公开（2026-12-02） |
| `anomaly_demo.zip` | Demo 视频 + 代表性输出；Demo 接收一张产品图，显示图像级分数、OK/NG 判定和像素级热图 | 开发分支 `claude/nice-dirac-z091c9` 的 `experiments/demo_and_reproduction_2026-12/artifacts/`（`main` 上不保存；可选：再上传到 GitHub Release） | 已完成（2026-12-02，4060） |
| arXiv（可选） | 改为 camera-ready 样式，在 Canvas 首页注明 arXiv ID | — | 团队决定不做 |

## 2. 提交前检查

### 报告
- [x] 作者姓名、单位、邮箱已填写（Zhixuan XU、Zichun ZHOU，HKUST(GZ)，2026-12-02）。
- [ ] 两位作者都通读过全文。
- [x] 24 条参考文献已核对（2026-12-02，改正三处，见 `docs/literature.md` 第 3 节）。
- [x] 重新生成并编译（2026-12-02）：`python report/make_assets.py`，然后 `cd report && latexmk -pdf main.tex`；无未定义引用，正文仍在第 8 页结束。
- [ ] 在浏览器里点一下摘要中的仓库链接，确认能打开（仓库已公开）。
- [x] 报告不加 Demo 截图（任务书不要求，第 8 页已满）。

### 仓库
- [x] 已通过 PR 合并到 `main`（PR #4、#5，2026-12-02）。
- [x] `python -m pytest -q tests` 通过。
- [x] `python scripts/verify_all_archives.py` 四个归档都通过。
- [x] 仓库已设为 public。
- [x] LICENSE：MIT（2026-12-02 添加；README 末尾说明了第三方部分各自的许可证）。
- [x] 仓库里没有数据集图片、模型权重、本机绝对路径或密钥：
      `git grep -n -I -E "/home/[a-z]+/|C:\\\\Users" -- ':!experiments' ':!docs'` 的输出应为空或只有示例路径。
- [x] README 链接了复现记录；视频和 zip 不在 `main` 上（在开发分支，可选上传到 GitHub Release 后在 README 加下载链接）。
- [ ] 删除已合并的旧分支（`codex/workflow-refresh-20261104` 已删；`codex/template-sensitivity-20261113`、`claude/submission-main`、`claude/readme-polish` 可删）。

### Demo
- [x] `anomaly_demo.zip` 里有 `demo.mp4`、`summary.csv`、`README.md` 和 24 张 `outputs/*.jpg`。
- [x] 视频为 H.264、1440×900、86 秒，分数、OK/NG 和热图清晰可读（已抽帧检查）。
- [x] 视频里四个案例的分数与归档一致（`record_demo.py --check` 通过）。
- [x] 复现检查结果已提交到 `experiments/demo_and_reproduction_2026-12/`（18 组与归档逐图完全一致）。

## 3. 一句话总结各部分在哪里

- Part 1、Part 2、Part 3 的主结果：`experiments/visa6_userplan_2026-11-04/`
- 消融、校准、效率：`experiments/visa6_round2_2026-11-06/`
- coreset 对照、留出六类、鲁棒性：`experiments/visa6_round3_2026-11-13/`
- Part 1 设计选择：`experiments/visa6_template_sensitivity_2026-11-13/`
- 报告的表和图：由 `report/make_assets.py` 从以上归档生成

## 4. 最后一步（作者本人）

- [ ] 两位作者通读 `report/main.pdf`。
- [ ] 在 Canvas 上传 `report/main.pdf` 和 `anomaly_demo.zip`（不要上传源代码文件）。
