# 提交清单

按任务书第 2 节（`docs/project_brief.pdf`）整理。Canvas 上只交 PDF 报告和 `anomaly_demo.zip`，代码以公开 GitHub 仓库的形式提交，不要把源代码文件传到 Canvas。

## 1. 交付物

| 交付物 | 任务书要求 | 位置 | 状态 |
|---|---|---|---|
| PDF 报告 | CVPR 模板，正文 6–8 页（不含参考文献）；摘要末尾放公开仓库链接；相关工作引用推荐阅读列表的全部论文；方法有流程图；实验有表格、定性对比、消融和失败案例分类；结论写局限和后续方向 | `report/main.pdf`（源文件 `report/`） | 初稿完成，正文到第 8 页；待作者信息、通读、引用核对 |
| 公开 GitHub 仓库 | README 写清依赖、数据准备、模型权重、训练和评测命令、代表性结果 | `README.md` | README 已更新；**仓库仍为 private**；尚未合并到 `main` |
| `anomaly_demo.zip` | Demo 视频 + 代表性输出；Demo 接收一张产品图，显示图像级分数、OK/NG 判定和像素级热图 | 4060 上生成（`docs/FINAL_4060_zh.md`） | 脚本已就绪并在合成数据上测试；待 4060 运行 |
| arXiv（可选） | 改为 camera-ready 样式，在 Canvas 首页注明 arXiv ID | — | 团队决定不做 |

## 2. 提交前检查

### 报告
- [ ] `report/main.tex` 的作者姓名、顺序、单位、邮箱已确认（目前是 Zhixuan Xu、Zichun Zhou，取自 git 记录）。
- [ ] 两位作者都通读过全文。
- [ ] 24 条参考文献已对照 DBLP 或出版方页面核对（清单见 `docs/literature.md` 第 3 节，最不确定的是 MVTec AD 2）。
- [ ] 重新生成并编译：`python report/make_assets.py`，然后 `cd report && latexmk -pdf main.tex`；无未定义引用，正文仍在第 8 页结束。
- [ ] 仓库公开后，在浏览器里点一下摘要中的链接，确认能打开。
- [ ] 如需在报告里加 Demo 截图，在 4060 任务完成后再加。

### 仓库
- [ ] 分支 `claude/nice-dirac-z091c9` 合并到 `main`（建议通过 PR，合并前再跑一次下面两条检查）。
- [ ] `python -m pytest -q tests` 通过。
- [ ] `python scripts/verify_all_archives.py` 四个归档都通过。
- [ ] 仓库设为 public（GitHub → Settings → General → Danger Zone → Change visibility）。
- [ ] 选定并添加 LICENSE（我们只以补丁形式使用 AnomalyDINO，Apache-2.0，不影响我们自己的许可证选择）。
- [ ] 仓库里没有数据集图片、模型权重、本机绝对路径或密钥：
      `git grep -n -I -E "/home/[a-z]+/|C:\\\\Users" -- ':!experiments' ':!docs'` 的输出应为空或只有示例路径。
- [ ] README 顶部的 “Demo video: to be added” 换成视频的实际位置（zip 内或网盘链接）。
- [ ] 已合并的旧分支 `codex/workflow-refresh-20261104`、`codex/template-sensitivity-20261113` 是否删除（需团队决定）。

### Demo
- [ ] `anomaly_demo.zip` 里有 `demo.mp4`、`summary.csv` 和 24 张 `outputs/*.jpg`。
- [ ] 视频能在普通播放器里打开，分数、OK/NG 和热图清晰可读。
- [ ] 视频里四个案例的分数与归档一致（`record_demo.py --check` 通过，或人工对照 `docs/FINAL_4060_zh.md` 第 5 步的表）。
- [ ] 复现检查结果已提交到 `experiments/demo_and_reproduction_2026-12/`。

## 3. 一句话总结各部分在哪里

- Part 1、Part 2、Part 3 的主结果：`experiments/visa6_userplan_2026-11-04/`
- 消融、校准、效率：`experiments/visa6_round2_2026-11-06/`
- coreset 对照、留出六类、鲁棒性：`experiments/visa6_round3_2026-11-13/`
- Part 1 设计选择：`experiments/visa6_template_sensitivity_2026-11-13/`
- 报告的表和图：由 `report/make_assets.py` 从以上归档生成
