---
title: 排错手册：日志信息 → 原因 → 处理（附真实重试日志解读）
skill: multi-3d-case-runner
category: pitfalls
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/compute.r:L145-L204
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/compute.r:L217-L231
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/compute.r:L244-L260
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/compute.r:L275-L322
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/radia_std.r:L76-L80
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/nextdt.r:L48-L54
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/material.r:L208-L218
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/material.r:L302-L303
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/material.r:L129-L131
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/Laser.r:L65-L66
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/newstate.r:L111-L112
  - MULTI-3D.2026.2/r94/CaseManager-1.1/run_case.r:L17-L24
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/output:L10407-L10427
  - manual_zh/chapters/ch11_running.tex §11.4
doc_ref: "manual_zh/chapters/ch11_running.tex §11.4; manual_zh/chapters/ch09_engine.tex §9.4"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 排错
  - CRASH BY
  - 重试
  - 日志判读
---

# 排错手册（pitfalls 的详细版）

> **TL;DR**：3D 引擎对失败步自动"缩步长重试"，偶发的 CRASH BY / dtB=-1 不用手管；
> 真正要干预的是"反复出现在同一时刻"的失败、NaN 和编译错误。先查下表，再看 §2 的
> 真实日志学会读重试段。

## 1. 排错表（信息原文 → 原因 → 处理）

| 日志信息 / 现象 | 原因 | 处理 | 锚点 |
|---|---|---|---|
| `CRASH BY` + `N cells with negative volume` | 网格畸变（内爆后期激波与界面相互作用），hydro 检查发现负体积单元并打印位置/质量明细 | 少量出现不用管（引擎缩步长重试）；反复在同一时刻 → 加密网格、增 `hcycles`、把 `aleoff` 推后 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L145-L204`（hydrocheck：算体积、打印 `N cells with negative volume`） |
| `radiation transport failed` | 辐射扩散解不出（多伴随畸形网格/负体积） | 同上；通常是负体积的伴生症状 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L217-L231`（radiacheck） |
| `nan values in q and/or dq` | SSI 求解出现 NaN | 查上一步是否已有负体积/表越界；缩小 `dtmax` | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L244-L260`（ssicheck） |
| `excesive temperature change` | 单步某节点温度变化 ≥ `deltaT`（默认 10000 eV）：激光沉积过集中或步长过大 | 增大 `deltaT` 或减小 `dtmax`；检查光束参数是否改错 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L275-L322`（stepcheck，比较 `state1.te - state.te`） |
| `nan in state variable` | 状态量出现 NaN：多为 EOS 表越界（密度过低/温度过高） | 查 output 的 error 行，扩大表的温密范围（见 multi-eos-format / multi-materials-db） | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L285-L299` |
| `unsolved cell order` | 辐射隐式求解的单元依赖图成环，`R26_order` 打破不了 | 畸形网格伴生症状；同负体积处理 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia_std.r:L76-L80` |
| `dtB = -1`、`new dt = -1`（nextdt 块） | 鬼能量占比 `factor` 超过 `dtghost`，整段作废重算 | 偶发不用管；频繁出现放宽 `dtghost`（0.04 → 0.06–0.08） | 判据 `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/nextdt.r:L48-L54`；打印 `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/nextdt.r:L67-L72` |
| `nu tables differ (1)/(2)` | 各材料不透明度表的群边界不一致 | 换用群边界一致的表（表问题找 multi-eos-format） | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L208-L218` |
| `opacity table for material X not loaded` | `work/` 缺该材料不透明度表，或表文件名写错 | 补表或改 `material.r` 里的文件名 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L302-L303` |
| `unknown material <name>` | `newstate.r` 引用的材料名在 `material.r` 里没有 | 两边名字对齐后重编译 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L129-L131` |
| `bad value of specs.param.master` | `master` 既不是 `<hybrid>` 也不是 `<NIF>` | 改 `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L21`；注意 NIF MG 算例没有 master 行 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/Laser.r:L65-L66` |
| `unsupported gclass <key>` | 对称性类名不认识（改过 newstate 或用错母本） | 用回原算例的 gclass 设置 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newstate.r:L111-L112` |
| `Case is assumed to be runing` | 存在残留 `ktag`，Manager 拒绝 Run/Clear | `pgrep -x multi3d` 确认无进程（注意可能根本没残留）→ `rm ktag` | `MULTI-3D.2026.2/r94/CaseManager-1.1/run_case.r:L17-L24` |
| `Allocated memory: N-M=K`，K≠0 | 内存未平衡释放：程序中途 exit/崩溃 | 被杀属正常；正常结束时仍非零可报告开发者 | 手册 ch11 §11.4 |
| 编译失败（RUN 阶段中断） | r94 翻译/编译错误 | 看 `klog`（翻译+编译）与 `klog2`（ar 一行）定位行号 | `MULTI-3D.2026.2/r94/CaseManager-1.1/run_case.r:L53-L57`（`system("RUN>klog 2>klog2")`） |

## 2. 真实重试日志怎么读（1G_25k，output 第 10407–10427 行）

```text
# MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/output:L10407-L10427（省略 8 行明细）
   compute() -------------------------------------   <- 第 354 步，dt = 64.4 ps
      time             = 8.50072e-09
      dt               = 6.44046e-11
      segflag          = 0                          <- 段内第 5 步（非段首）
   ascii_output() --------------------------------
      CRASH BY                                       <- 这一步失败
      rem              = 4 cells with negative volume
      ...（rem 打印 4 个负体积单元的 i,x,y,z,r 与 masses）
   compute() -------------------------------------
      time             = 8.2431e-09                  <- 回到段首（step 350 的状态）
      dt               = 4.5541e-11                  <- 64.4 ps × √0.5 = 45.5 ps
      segflag          = 1                           <- 新段的第一步
   ascii_output() --------------------------------
      step             = 351                         <- step 从 351 重新编号
```

读法：失败步**没有 step 行**，只有 `CRASH BY` + `rem` 明细；引擎把整段作废、
从段首状态以 `dt × √0.5` 重算（重试公式与 ntrymax=4 的大回退见手册 ch09 §9.4）。
`output.csv` 里因此出现重复步号——取每个步号最后一次记录。
2026-12-21 实测：1G_25k 全程 20 处 CRASH BY、31 次 `project to a new grid`，
全部被引擎自动消化并正常结束，物理结果不受影响。

## 3. 什么时候该人工干预

- CRASH BY / dtB=-1 **反复出现在同一时刻**（对照 output.csv 的 time 列）且步长缩到
  明显小于同段其他时刻 → 网格死点：加密网格、增加 `hcycles`、推后 `aleoff`，
  或退回更早的 RESTART 续算；
- 步号**倒退超过 10**（大回退频繁）→ 按 `ntrymax` 4 → 6 放宽（手册 ch09 §9.9）；
- 出现 NaN → 停下查表，不要盲目重跑（同一错误重跑结果一样）；
- 编译失败 → 修语法，看 klog 行号；
- 磁盘写满（B 文件每帧 1 MB 量级 × 101 帧 + RESTART 每个 2.5–10 MB）。

## 4. 与其他部分的耦合

| 方向 | 关联 | 关系 |
|---|---|---|
| 摘要版 | `../knowledge/pitfalls.md` | 一页速查表 + agent/pitfalls/ 档案索引 |
| 监控 | `../knowledge/monitoring_restart.md` | 健康度指标、续算机制 |
| 引擎原理 | 手册 ch09 §9.4（失败与重试）、§9.9（调参建议） | 重试公式、ntrymax/dtghost 建议 |

## 5. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（所有信息原文均 grep 自算例内 .r 文件；重试日志取自真实 output） | claude |
