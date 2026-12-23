---
title: 真实运行记录：M3D_spherical_1G_25k（2026-12-21）
skill: multi-3d-case-runner
category: reference
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/cputime:L1-L2
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/INFO.summary:L4-L12
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/output:L14470-L14476
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/output.csv:L681-L681
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/output:L14-L31
  - manual_zh/chapters/ch11_running.tex §11.5
doc_ref: "manual_zh/chapters/ch11_running.tex §11.5; manual_zh/chapters/ch13_cases.tex §13.1"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 运行记录
  - 实测
  - 能量收支
  - 1G_25k
---

# 真实运行记录：M3D_spherical_1G_25k（2026-12-21 实测）

> **TL;DR**：本机普通工作站、单进程单线程，470 步跑完 10 ns 灰体算例，
> 墙钟 26 min 44 s，CPU 1592.17 s，20 次 CRASH BY 全部自动重试消化，
> 正常结束（memory = 0）。本页数字全部当场复核（2026-12-22 复查一致）。

## 1. 运行条件与命令

- 环境：普通 Linux 工作站、无显示器（未设 DISPLAY），`work/Manager2015 RUN` 启动；
- 算例：M3D_spherical_1G_25k（球形腔 1/48 块、灰体 ng=1/ngflag=0、
  dtghost=0.04、times 0–10 ns @0.1 ns、24178 单元）；
- 编译：`x.2.library` 约 6 s + `x.2.build multi3d`（同一套 RUN 对十个算例通用）。

## 2. 初始化日志（output:L14-L31，摘录判读点）

`solid3dA cells = 24178`、`solid3dB cells = 25747`、`materials = 5`，随后逐个
`loaded table DT.eos.data`；第一步 `compute() time = 0, dt = 2e-11`（= dtinit 20 ps）。

## 3. 耗时与 CPU 分项

`cputime:L1-L2`（/usr/bin/time 原文）：

```text
1386.24user 213.18system 26:44.40elapsed 99%CPU (0avgtext+0avgdata 865044maxresident)k
6280inputs+963120outputs (12major+80061030minor)pagefaults 0swaps
```

`MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/INFO.summary:L4-L12`（cpu 回调分项，`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/cpu.r:L1-L29` 生成）：

| 项 | 值 |
|---|---|
| Total CPU | **1592.17 s** |
| radia | 70.05 % |
| hydro | 15.00 % |
| laser | 12.03 % |
| ale | 1.83 % |
| heat / ssi | 0.12 % / 0.08 % |
| rest | 0.91 % |

每步 ≈ 1604 s / 470 ≈ **3.4 s**；手册同算例 734 s（Xeon Gold 6248），
本机约为其 2.2 倍（手册 ch13 §13.1 表 + 本机实测）。

## 4. 引擎行为统计（grep 实测）

| 项 | 值 | 说明 |
|---|---|---|
| 有效步数 | 470（csv 最后 step 号；含重试的原始行 680 行） | 重试造成重复步号 |
| CRASH BY | 20 次 | 全部负体积，引擎缩步长重试消化 |
| project to a new grid | 31 次 | 段末 ALE 重映 |
| RESTART 末链 | RESTART43–46（各约 2.4 MB） | nrestart=4 滚动 |
| B 文件 | 101 个（B0 … B1e-08） | = times 元素数 |
| 结束时刻 | t = 1.01575e-08 s（10.16 ns） | 超过 max(times) 即停 |

## 5. 能量收支（末步，MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/output.csv:L681）

step 470、t=1.01575e-08：`enint = 3.06282e+11`（**30.6 kJ**）、
`enkin = 9.29087e+10`（**9.3 kJ**）、`enghost = -3.63091e+09`（**-363 J**，
约为 enint 的 1.2%——健康）；laserin/laserabs = 0（脉冲 9.4 ns 已结束）。
构造值核对：镜像块内注入 = 3.0 MJ/48 = **62.50 kJ**（beams 归一 `3e+13` erg），
与 10.16 ns 时 enint+enkin+损失 的量级相容。
（单位：csv 数值为 erg，1 J = 1e7 erg。）

## 6. 正常结束证据（output:L14470-L14476，尾部原文 ≤12 行）

```text
      dtA              = 1e+18            <- dtmax 表退化，判据 A 不限制（见 pitfalls）
      dtB              = 3.26417e-11      <- 鬼能量判据给出的新步长
      new dt           = 3.26417e-11
   multi3d()--------------------------------------
      end time   : Mon, 21 Dec 2026 12:03:00 +0800
**************************************************
Allocated memory: 1017727610-1017727610=0     <- 内存分配/释放平衡，正常结束
```

ktag 已被 proceso 删除；cputime/INFO.summary 在场。

## 7. 下一步

- 出图/剖面：接 multi-3d-postproc（消费 `B<时间>` 与 `<时间>.d`）；
  GUI 内可用 scanoutput 读 output.csv（重试步取 Select valid steps）；
- 同配置多群对照：跑 M3D_spherical_MG_25k，比较辐射温度与内爆时间
  （见 `../recipes/first_3d_case.md` §3）；
- 本算例可作 3D 流程的"金标准"基准：换环境后先复跑它核对 470 步/1592 s 量级
  （不同 CPU 会有差异，量级一致即可）。

## 8. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（2026-12-21 实测、2026-12-22 复核） | claude |
