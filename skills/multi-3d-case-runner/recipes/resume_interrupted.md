---
title: 中断后续算（resume）流程单
skill: multi-3d-case-runner
category: recipes
source_anchors:
  - MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L143-L168
  - MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L145-L150
  - MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L180-L198
  - MULTI-3D.2026.2/cases/M3D_spherical_turbo/RUN:L1-L14
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_130k/cputime:L1-L1
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_130k/output:L1856-L1869
  - manual_zh/chapters/ch11_running.tex §11.3.3
doc_ref: "manual_zh/chapters/ch11_running.tex §11.3; manual_zh/chapters/ch09_engine.tex §9.2"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 续算
  - RESTART
  - ktag
  - 流程单
---

# 中断后续算（resume）流程单

> **TL;DR**：确认无进程 → 清理残留 ktag → 再跑一次 `./RUN`（或 Manager RUN）→
> 用"段首 time 不是 0"确认真的续上了。引擎自动从最后一个健康 `RESTART` 继续，
> 日志与 output.csv 都是追加。

## 0. 什么时候用本单

机器断电、进程被杀、`cputime` 里是 `Terminated`、或手动停止后想继续——
只要 `RESTART*` 还在，就不用从头算。

## 1. 确认没有还在跑的进程（不要凭 ktag 判断）

```bash
pgrep -x multi3d | while read p; do echo "$p $(readlink /proc/$p/cwd)"; done
```

- 有输出且 `/proc/PID/cwd` 是**本算例**目录 → 还在跑，别续算，回 monitoring_restart §2 判断是否卡死；
- 有输出但 cwd 是**别的算例** → 不能动它，更不能 `pkill -x multi3d`（会误杀，见
  `agent/pitfalls/pkill-pattern-kills-other-case-runs.md`）；
- 无输出 → 安全，继续下一步。

## 2. 处理 ktag

```bash
cd $MULTI/cases/<算例>
ls ktag 2>/dev/null && rm ktag    # 有残留就删；没有也正常——被 SIGTERM 的进程
```

进程被杀后 `sh proceso` 往往正常收尾删掉了 ktag（实例：M3D_spherical_MG_130k 被杀后
`ktag` 不存在、`cputime:L1` 只有一行 `Terminated`）——所以"ktag 不在"不代表"算完了"，
正常结束的判据见 `../knowledge/monitoring_restart.md` §3。

## 3. 重新启动

```bash
cd $MULTI/work && ./Manager2015 RUN $MULTI/cases/<算例>    # 或 cd 算例目录 && ./RUN
```

RUN 每次都重跑 `x.2.library`（`RUN:L1`），所以改动过的 `*.r` 会重新编译后再续算。

## 4. 确认真的从 RESTART 续上了（日志证据）

```bash
sleep 20 && grep -A2 "compute()" <算例>/output | tail -9
```

判据：新段首 `compute()` 的 **time 不是 0**、随后的 `ascii_output()` 里 **step 接着
中断前的编号**；第一帧二进制输出之前不会有网格/材料初始化块（`newstate()` 只在
状态链为空时被调用，`MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L145-L150`）。
反面证据：日志重新出现 `3D cells = ...`、`materials = ...` 初始化块 = 从头算了
（说明 RESTART 链被误删，检查是否有人跑过 CLEAR）。

实例（M3D_spherical_MG_130k，2026-12-22 现场核对）：中断于 step 46、t=5.23058e-10，
目录里 `RESTART1`–`RESTART4` 四个状态；续算会从 `RESTART4` = 段首
step 40、t=4.79133e-10 接上（该段的 `dtB=-1` 作废与段首见
`output:L1856-L1869`），最多损失不足一段（≤10 步）。

## 5. 中途改参数再续算（可以，但有边界）

- **会生效**：`parameters.r`（`dtghost`、`aleoff`、`dtmax`、`times`…）、`beams_*.r`
  ——RUN 重新编译它们。典型用法：9 ns 处停下，把 `aleoff` 改小后继续。
- **不生效/危险**：网格、材料列表、初始条件——`newstate` 不会被再次调用
  （`MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L145-L150`），改了只会造成"状态与新代码不匹配"的隐患；
  真要改这些，走 §7 从头开始。
- 续算后 `output.csv` **没有新表头**、列序不变（ascii_output 原样追加，
  列由 `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/ascii_output.r:L42-L56` 的 list 决定）。

## 6. 注意事项

- 不要删 `RESTART*`、`k_temporal`、`solid3dA`、`solid3dB`、`static_cn1/2`；
- 引擎取"最后一个健康状态"：若最后状态 `ntry >= ntrymax`（病态），会自动删掉它
  退到前一个（`MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L143-L168`），所以偶见的"续算后步号倒退 ≤10"是正常回退；
- 状态链只保留最新 `nrestart` = 4 个（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/User.r:L47`），更早的已被引擎清理，不是丢失；
- 续算语义详解：`agent/pitfalls/m3d-restart-chain-resume-semantics.md`；
  正常结束后的 RESTART 也会保留——此时再 RUN 会把最后一段重算一遍后很快结束
  （手册 ch09 §9.7）。

## 7. 想从头重算

`Manager2015 CLEAR <算例>`（或等价 find 命令，见
`../knowledge/monitoring_restart.md` §7）——删除全部状态与产物、只留源文件，
**不可恢复**；需要的结果先归档。

## 8. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（MG_130k 段首/状态链数据为当日现场核对） | claude |
