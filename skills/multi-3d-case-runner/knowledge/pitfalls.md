---
title: 3D 算例陷阱摘要表（索引到 agent/pitfalls/ 档案）
skill: multi-3d-case-runner
category: pitfalls
source_anchors:
  - MULTI-3D.2026.2/r94/CaseManager-1.1/run_case.r:L17-L24
  - MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L145-L150
  - MULTI-3D.2026.2/r94/CaseManager-1.1/clear_case.r:L73-L86
  - MULTI-3D.2026.2/cases/M3D_spherical_turbo/parameters.r:L105-L105
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L118-L118
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/compute.r:L145-L204
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/ascii_output.r:L21-L28
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/nextdt.r:L23-L28
  - manual_zh/chapters/ch11_running.tex §11.4
doc_ref: "manual_zh/chapters/ch11_running.tex §11.4"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 陷阱
  - ktag
  - 误杀
  - 续算
  - 清理
---

# 3D 算例陷阱摘要表

> **TL;DR**：一页速查——现象 → 根因 → 处理 → 档案。详细解读与日志原文见
> `../knowledge/troubleshooting.md`；档案全文在 `agent/pitfalls/<文件名>`。

## 1. 摘要表

| 现象 | 根因 | 处理 | 档案 |
|---|---|---|---|
| `Manager2015: Case is assumed to be runing` | 残留 `ktag`；Manager 见 ktag 就拒绝 Run/Clear | `pgrep -x multi3d` 确认无进程后 `rm ktag`。注意：进程被杀后 ktag 可能**已经不在**（proceso 正常收尾删掉它），别把"ktag 在"当"在跑" | `agent/pitfalls/m3d-ktag-stale-blocks-manager.md` |
| `pkill -x multi3d` 杀掉了**别的**正在跑的算例 | 所有 3D 算例的可执行文件同名 `multi3d`，进程名不含算例路径（2026-12-21 误杀 M3D_spherical_MG_130k） | 按 PID + `/proc/PID/cwd` 定位后只 kill 目标 PID | `agent/pitfalls/pkill-pattern-kills-other-case-runs.md` |
| 想按名字杀进程但 `killall multi3d`/`pkill` 无法区分算例 | 同上，同名可执行文件是 3D 版的固有设计 | 同上；也可先查 `output.csv` 是否还在长再决定 | `agent/pitfalls/pkill-cannot-kill-multi-by-name.md`（既有） |
| 以为续算会重跑初始条件 / 以为改网格再续算也生效 | `get_state` 只在状态链为空时才调用 `newstate`（`MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L145-L150`）；续算读最后一个健康 RESTART | 续算只换参数（parameters/beams 会重编译生效）；换网格/材料必须 CLEAR 从头 | `agent/pitfalls/m3d-restart-chain-resume-semantics.md` |
| 无 GUI 时不知怎么清空算例；或 CLEAR 把想留的产物删了 | CLEAR 按 FILELIST 保留源文件、删掉其余一切（`MULTI-3D.2026.2/r94/CaseManager-1.1/clear_case.r:L73-L86`），不可恢复 | 用 `Manager2015 CLEAR` 或等价 find 命令；先归档 output.csv/INFO.summary/B 文件 | `agent/pitfalls/m3d-case-clear-no-script.md` |
| 用 turbo 算例做物理分析，步长异常大、结果不可信 | turbo 的 `dtghost`=4（球）/1e12（NIF），等效关闭鬼能量判据 B | turbo 只用于安装检查；物理用 1G_25k/MG_25k | `agent/pitfalls/m3d-turbo-dtghost-disabled.md` |
| `CRASH BY ... negative volume` 反复出现在同一时刻 | 网格死点（内爆后期畸变），任意小步长都算不动 | 加密网格 / 增 `hcycles` / 推后 `aleoff`；偶发的交给引擎重试即可 | `agent/pitfalls/m3d-crash-by-negative-volume-retry.md` |
| 设了 `dtmax` 却不起作用，日志里 `dtA = 1e+18` | 出厂表 `[0:0, (25:25)*1e-12]` 两点同为 0，任何 t>0 都越界返回默认 1e18 | 写成有意义的"时间-步长"表，如 `[0:1e-8, (20e-12:20e-12)]` | `agent/pitfalls/m3d-dtmax-table-degenerate.md` |
| `output.csv` 同一步号出现多行，画曲线跳变 | 失败段被引擎作废后从段首重算，每步各追加一行 | 画图取每个步号最后一次记录（GUI scanoutput 的 Select valid steps 同理） | `agent/pitfalls/m3d-output-csv-duplicated-steps.md` |

## 2. 每行一句话依据（源码锚点）

- ktag 拒绝逻辑：`MULTI-3D.2026.2/r94/CaseManager-1.1/run_case.r:L17-L24`（存在 ktag 即返回 error）。
- 续算不重跑 newstate：`MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L145-L150`（链空才 `exec(specs.ctrl.newstate,...)`）。
- CLEAR 的 tar/rm/tar：`MULTI-3D.2026.2/r94/CaseManager-1.1/clear_case.r:L73-L86`。
- turbo 关闭判据 B：球形 `MULTI-3D.2026.2/cases/M3D_spherical_turbo/parameters.r:L105`（dtghost=4）；
  NIF turbo 同行号为 1e12。
- 负体积检查与明细打印：`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L145-L204`。
- 失败步只打 CRASH BY（无 step 行）：`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/ascii_output.r:L21-L28`。
- dtmax 查表越界给 1e18：`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/nextdt.r:L23-L28`；出厂退化表 `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L118`。

## 3. 什么时候写新档案

出现下列情况之一，就把该现象升级为 `agent/pitfalls/m3d-*.md` 单独档案：

1. 同一现象在两次运行或两个算例里复现，且一句话摘要说不清处理步骤；
2. 处理步骤依赖具体数字（行号、阈值、文件名），需要源码锚点支撑；
3. 属于"看起来像 bug 其实是设计"的语义类问题（如续算语义、CLEAR 范围），
   下次大概率还会被误判。

新档案的最小结构：现象（含日志原文一行）→ 根因（源码锚点）→ 处理步骤（可抄命令）→
复现记录（日期、算例）。写完把本表加一行，档案列填文件名。

## 4. 与 1D/2D 版 runner 的关系

ktag"运行中标志 + 残留需人工清理"的语义与 `multi-case-runner`（1D/2D）一致，
但 3D 有三点不同：可执行文件统一叫 `multi3d`（按名杀进程危险）、状态链
`RESTART*` 由引擎自动管理（1D 无状态链）、重试会在 `output.csv` 留下重复步号。
从 2D 迁移过来的习惯——"pkill multi"、"清 fort.10"——在这里分别要换成
按 PID 杀进程与 `Manager2015 CLEAR`。

## 5. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（9 条，全部对照源码/实测；档案文件由主 agent 写入 agent/pitfalls/） | claude |
