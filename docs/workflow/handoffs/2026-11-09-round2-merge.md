# 第二轮结果并入主分支；C/D/F 移出范围

状态：已完成
完成日期：2026-11-09
执行者：Claude（分支 `claude/nice-dirac-z091c9`）

## 输入与实现
- 合并：`origin/main`（`2fc0dc2`，含 23 步工作流）并入 `claude/nice-dirac-z091c9`，唯一冲突 `TASKS_zh.md` 采用工作流版入口并补充第二轮与操作指南链接。
- 团队决定（2026-11-09）：C/D/F 不做，删除提示词 13–15（Git 历史 `2fc0dc2` 可查）；其余可选范围（E 完整、十二类、鲁棒性）保留并计划完成。
- 更新：`TASKS_zh.md`、`docs/workflow/README.md`、`STATUS.md`、`EVIDENCE.md`，以及提示词 06/11/12/18 的“已有成果”。
- 代码：`paired_bootstrap.py` p 值上限（`2b022b2`）、`MPLBACKEND=Agg`、`relocate` 兼容 `test/anomaly` 与 `test/bad`（`75f8f50`）。

## 复现与验收
- 第二轮证据 `experiments/visa6_round2_2026-11-06/` 复核：8 个新方法的 AUROC 从逐图预测重算一致；144 组校准阈值与第一轮相同；参考/校准/额外训练图无重叠。
- `python -m pytest -q tests` 通过；`python scripts/verify_published_results.py` 通过（源代码哈希改为在记录的提交 `aa9b546` 上核对，之后的代码扩展只提示、不报错）。

## 下一步
- 先为 12（随机对照、预算曲线）、16（十二类）、17（鲁棒性）写方案和判读规则，再按 `docs/RUNBOOK_zh.md` 一次运行。
