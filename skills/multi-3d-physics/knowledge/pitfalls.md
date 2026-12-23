---
title: MULTI-3D 踩坑摘要表（现象/根因/处理/档案）
skill: multi-3d-physics
category: pitfalls
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L145-L204
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L131-L146
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/beams_hybrid.r:L34-L36
  - MULTI-3D.2026.2/cases/M3D_spherical_turbo/parameters.r:L105-L112
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/nextdt.r:L26-L28
  - MULTI-3D_manual_zh.pdf §9.5
doc_ref: "MULTI-3D_manual_zh.pdf §9.4-§9.5, §13.3"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 陷阱
  - 负体积
  - ngflag
  - dtghost
  - dtmax
---

# MULTI-3D 踩坑摘要表

> **TL;DR**：五个高频误判：CRASH BY 不是崩溃、奇偶步结果有差异是 ngflag 设计、beams 日志 energy 是归一前值、
> turbo 算例步长判据被关、出厂 dtmax 表不生效。详细档案在 `agent/pitfalls/`（本表只给文件名）。

## 1. 原理 / 设计动机

3D 算例的输出形态与 2D 差异大：失败会被引擎自动重试（日志出现重复步号）、多群辐射按奇偶步交替求解、
光束配置硬编码在算例文件里。这些"看起来像 bug"的行为都有明确源码依据；本条目是速查索引，
逐条档案（完整复现、日志样例、处理步骤）由 `agent/pitfalls/m3d-*.md` 承载。

## 2. 摘要表

| 现象 | 根因 | 处理 | 档案（agent/pitfalls/ 下文件名） |
|---|---|---|---|
| 日志出现 `CRASH BY` + `rem = N cells with negative volume`，随后步号倒退重跑 | hydrocheck 检出负体积/NaN，**不是致命错误**，引擎自动缩小步长重试（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L145-L204`） | 等它自己恢复；同一步反复失败才需要人工干预（加密网格/缩 dtmax/调 ALE 窗口） | `m3d-crash-by-negative-volume-retry.md` |
| 相邻两步的辐射量/温度带奇偶差异，输出曲线有"锯齿" | `ngflag=1` 时 20 群按步号奇偶各解 10 群、源函数乘 2（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L131-L146`） | 属设计折中：时间步足够小时被平均掉；要消除就 ng=1 或 ngflag=0（机时代价） | `m3d-ngflag-odd-even-group-split.md` |
| 日志 `beams_hybrid() ... energy = 2.05 MJ`，但 output.csv 积分出别的能量 | 打印的是脉冲表**归一前**的梯形积分；实际驱动用的是 L36 归一后的标称值（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/beams_hybrid.r:L34-L36`） | 物理分析一律以 output.csv 的 laserin 积分为准（对称块内 = 标称能量/48） | `m3d-beams-energy-log-pre-normalization.md` |
| turbo 算例步长异常大、鬼能量占比超标也不减步 | `dtghost` 设为 4 / 1e12，ghost 判据形同关闭（`MULTI-3D.2026.2/cases/M3D_spherical_turbo/parameters.r:L105`；NIF_turbo 为 1e12） | turbo 只用于安装检查（手册 §13.3），物理分析勿用；可用 `diff` 对照 MG_25k 的 parameters.r 确认差异 | `m3d-turbo-dtghost-disabled.md` |
| 设了 dtmax 却不起作用，日志 `dtA = 1e+18` | 出厂表 `[0:0, (25:25)*1e-12]` 两个时间点都是 0，t>0 全部越界返回默认值 1e18（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/nextdt.r:L28`；表定义 `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L118`） | 想限步长就写有意义的表，如恒定 20 ps：`[0:1e-8, (20e-12:20e-12)]`（手册 §9.5） | `m3d-dtmax-table-degenerate.md` |

## 3. 要点速查

- 判断"是否真的在失败循环"：`grep -c "CRASH BY" output` 与步号序列对照；偶发 CRASH + 自动恢复属正常内爆后期行为。
- 奇偶差异的自查：把 `state.step%2` 与该步 ng 解的群组（MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L132-L141）对上即可解释。
- turbo 与 MG_25k 的 parameters.r 实际差异（`diff` 实测）：ng 1/20、ngflag 0/1、dtghost 4/0.04、times 5/10 ns。
- dtghost 判据 B 的机制：factor > dtghost → dtB=-1 → 整段作废重试；否则按 sqrt(factor/dtghost) 调整
  （手册 §9.5，`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/nextdt.r:L44-L55`）。

## 4. 典型用法

```bash
cd <算例目录>
grep -c "CRASH BY" output          # 失败重试次数
grep "excesive temperature change" output | tail   # 温度跳变被拦
grep "dtA " output | tail          # 判据 A 是否恒为 1e+18（dtmax 未生效）
diff parameters.r ../M3D_spherical_MG_25k/parameters.r   # 与标准算例的差异
```

## 5. 与其他部分的耦合

| 方向 | 关联部分 | 关系 |
|---|---|---|
| 上游 | compute 四道检查 / nextdt 两判据 | 陷阱的判定逻辑都出自这两处 |
| 档案 | agent/pitfalls/m3d-*.md | 主 agent 维护的完整档案；本表只索引文件名 |

## 6. 常见错误

| 错误信息 | 原因 | 修复 |
|---|---|---|
| `CRASH BY`（误读为程序崩溃） | 检查函数拒绝本步，非致命 | 看后续步是否恢复；只有连续同一单元才人工干预 |
| `dtB = -1, new dt = -1` | 鬼能量占比超 dtghost | 正常保护；频繁时按手册 §9.9 放宽 dtghost 到 0.06-0.08 |

## 7. 已知陷阱 / 与文档的差异

- 本文件即陷阱索引本身；未列入表的候选（如 beams_hybrid 球形算例轴向束 mask 被覆盖）见 `laser.md` §7。

## 8. 延伸阅读

- 手册 `MULTI-3D_manual_zh.pdf §9.4`（失败与重试）、`§9.5`（nextdt 两判据）、`§13.3`（推荐的运行顺序）
- `overview.md` §3（检查函数与日志原文对照表）

## 9. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（逐条对照 compute.r/radia.r/beams_hybrid.r/nextdt.r/parameters.r 与 diff 实测） | claude |
