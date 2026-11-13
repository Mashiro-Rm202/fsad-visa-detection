# 第三轮实机结果：步骤12、16、17

状态：已完成
完成日期：2026-11-13
执行者：Codex（工作分支 `claude/nice-dirac-z091c9`）

## 输入与实现

- 运行提交 `9b9bccf64224c47113ce8ffa0e100e93215b0afc`，按 [round3_plan.md](../../round3_plan.md) 预注册参数执行，无模型或协议改动。
- 同一RTX4060、同一权重/数据；第一、二轮和 `splits/visa/` 只读。来源及哈希见新结果的 `runtime_provenance.json`、`weights_and_hardware.json`、`extra_split_manifest.json`。
- 统计输入的配对图像ID生成避开本机Series.map/pathlib路径解析故障，用字符串replace/rsplit保持相同label/basename键；E/留出六类121行同种子重算逐字节一致，详见 `statistics_compatibility_fix.json`。模型、公式和随机种子未变，未断言底层环境根因。
- 只调整仓库外调度：GPU从1路到2路，轻量组合试3路；重型A组合最多2路。按用户要求18:30暂停，保留1630组，得到继续授权后补齐38组。

## 复现

```bash
python -m pytest -q tests
bash scripts/run_round3.sh
```

先按 [RUNBOOK_zh.md第8节](../../RUNBOOK_zh.md) 配置本机数据、权重、第三轮输出和独立归档目录。实际按同一脚本分批/拆分独立变体调度；每组均1/2/4/8-shot、seed0/1/2，完成标记最后写入，续跑不重复计算完成配置。

- 9项自检通过，官方划分重新生成比对通过；冒烟步骤E1/T0/T1/R1/S完整通过后清理临时结果，保留日志。
- C0共12组逐图分数与第一轮完全一致，最大差值0。
- 全部1668组、276,072条预测；E新增360组、新六类216组、鲁棒性1080组、C0 12组。
- E5在精度进程全部退出后独占GPU，7变体×6类共42组、420次预测，cache关闭；CPU线程4，4-shot/seed0，每类10图及2次预热。

## 输出与验收

- [第三轮结果与Conclusions](../../../experiments/visa6_round3_2026-11-13/README.md)：E同预算对照、留出六类及十二类、固定扰动与差中差的CI/p和判读；保留正负结果，主方法仍是A。
- [audit.json](../../../experiments/visa6_round3_2026-11-13/audit.json)：完整网格、参考/校准、测试路径/标签、逐图AUROC/AP及操作点复算；1080组扰动阈值与干净值一致（容差及最大差值见审计）。像素指标检查范围，不用量化地图复算替换原指标。
- 新增 `splits/visa_extra/` 78份名单随结果提交；原六类划分和已发布记录的保护快照通过验证。
- 小归档无本机绝对路径，不含数据、权重、热力图。文本LF及manifest逐文件校验，提交时再核对Git blob哈希。

## 下一步

- 按结果目录Conclusions整合报告，不以测试结果追加比例、强度或组合搜索。
- 文献笔记、主流程图、最终报告、演示录像/ZIP、干净环境复现仍按STATUS剩余项处理。
- 仅推送工作分支；本次不创建PR、不合并main。
