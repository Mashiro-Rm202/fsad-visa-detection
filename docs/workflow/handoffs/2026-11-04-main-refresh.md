# 主分支刷新与 23 步进度同步

状态：已完成本地核对、工作流恢复和新分支提交前验收；远端状态以分支和 Git 记录为准
完成日期：2026-11-04
执行者：Codex

## 输入与基线

- 远端主分支刷新前本地基线：`d6f4c91`。
- 远端主分支最新合并提交：`233a7a756d39ef3e383c0bbd49171a5c87c0309c`。
- 用户补跑来源：`claude/nice-dirac-z091c9` / `aa9b546`，结果位于 `experiments/visa6_userplan_2026-11-04/`。
- 本次工作分支：`codex/workflow-refresh-20261104`，从最新 `origin/main` 创建。

## 核对到的变化

- 主改进从早期 B 变为 A：448+672 多分辨率融合。
- 用户补跑包含 432 个新配置和 72 个官方输出重新评测，共 504 配置、80,640 条测试预测。
- 已增加 A 的 672 单尺度控制、ECC 对齐对照、Pixel AP/AUPRO、small-area 分析、独立 cache-disabled benchmark、24 张演示输出、30 个 FP/FN 面板和新的审计/manifest。
- 原工作流入口在主分支合并时被移动到 `experiments/history/main_ca0abb9_2026-11-04/workflow/`；本分支将其恢复到 `docs/workflow/`，并同步为最新成果。

## 文档变更

- 更新 `docs/workflow/README.md`：主线、结果目录、504 配置和 23 步索引。
- 更新 `docs/workflow/STATUS.md`：6 步已完成、9 步部分完成、8 步待开始。06 保留 ECC 成果并补 ORB，11 保留多尺度成果并补多层。
- 更新 `docs/workflow/EVIDENCE.md`：A/B/ECC 数字、审计文件、测试范围和未覆盖边界。
- 更新 `docs/workflow/PROTOCOL.md`：A 主改进、672 控制、B 负向对照和最新测速协议。
- 保留全部 23 份提示词，修正旧脚本入口、B 两种机制、数据布局和已发布名单；复用当前源码和结果，不改动实验数值。
- 恢复并适配 `scripts/verify_published_results.py`，使检查者可以验证当前 504 组轻量证据。

## 验证

在 Windows 本地 `.venv` 执行：

```text
python tests/test_metrics.py
metrics tests passed
python tests/test_data.py
data tests passed
python scripts/verify_published_results.py --data-root ../data/VisA_pytorch/1cls
504 runs, 80640 predictions, 97 file hashes, 4 source hashes, 78 split lists verified
```

额外核对本机数据图片 ID/标签、异常掩码存在性、参考/校准名单；重算 504 组 image AUROC/AP，核对 432 组阈值决策，均通过。本地缺完整 WSL2 maps，未重算像素指标或重跑 504 个 GPU 配置。历史 `audit.json` 与本次公开证据核验分别保留。

## 后续

优先完成 01/22 的干净环境核验，再处理 19/20/21/23 的录像、流程图、报告和 ZIP。E/C/D/F、十二类和鲁棒性仍按各自提示词独立建立结果目录。项目明确不做 ArXiv。
