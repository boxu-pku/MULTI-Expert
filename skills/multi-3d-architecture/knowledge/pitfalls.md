---
title: MULTI-3D 踩坑摘要表
skill: multi-3d-architecture
category: pitfalls
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L111-L112,L118,L124-L125
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newstate.r:L120-L132,L175-L178
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/FILELIST:L1-L5
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/beams_hybrid.r:L34-L36,L115-L117
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/nextdt.r:L26-L28
doc_ref: "MULTI-3D_manual_zh.pdf §9.5, §10, §4.8"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 踩坑
  - parameters
  - newstate
  - 激光
---

# MULTI-3D 踩坑摘要表

> **TL;DR**：五个已核实的 3D 特有坑：parameters.r 双重赋值后者生效、newstate 注释与材料不符、
> 算例没有 CLEAR 脚本、激光日志打印归一前能量、dtmax 出厂表退化不生效。
> 详细档案由主 agent 写入 `agent/pitfalls/`，本表是索引。

## 1. 原理 / 设计动机

3D 树从 2D 继承了"算例即源码副本"的模式，参数在 r94 里顺序赋值、注释与代码各自演化，由此产生一批
"读代码会误解、跑程序才发现"的坑。本条目把已逐行核实者集中成表，处理办法只写要点。

## 2. 踩坑摘要表

| 现象 | 根因 | 处理 | 档案 |
|---|---|---|---|
| 改 dtinit/dtfactor 没生效 | parameters.r 里各写了两次，后者覆盖：dtinit L111-L112（10e-12→20e-12）、dtfactor L124-L125（1.2→1.5） | 只认每个成员的最后一次赋值；或删掉前一行 | m3d-parameters-duplicate-assignments.md |
| 以为腔壁是金（Au） | newstate.r 区域注释写 "hohlraum walls (Au)"，但 L175-L176 材料列表第 5 项是 material("U")，密度 19.05 也是铀 | 以 state.mat 列表为准；material.r 里 Au 已定义未用 | m3d-newstate-comment-au-vs-uranium.md |
| 找不到 3D 算例的 CLEAR 脚本 | 3D 算例没有 CLEAR；FILELIST 只保留 FILELIST/DEPENDENCES/RUN/*.r/cmp_r | 手动删编译产物与输出（output、output.csv、B*、RESTART*、INFO.summary、cputime、ktag），或用 GUI Manager 的 Clear | m3d-case-clear-no-script.md |
| 日志里 beams 的 energy 与设定能量对不上 | beams_hybrid.r 先算数字化脉冲的能量（L34-L36），再把功率归一到 3e13 erg/s；日志 L115-L117 打印的是**归一前**能量 | 以归一后总功率（3 MJ / 130k 算例 3.5 MJ）为准；对比 1D/2D 时换算 1 MJ=1e13 erg | m3d-beams-energy-log-pre-normalization.md |
| 设了 dtmax 却不限步长（日志 dtA=1e+18） | 出厂表 `[0:0, (25:25)*1e-12]` 两个时间点都是 0，nextdt.r 查表（L26-L28）对任何 t>0 越界返回默认 1e18 | 要限步长须自设两个不同时间点的表（手册 §9.5 给出恒定 20 ps 的示例） | m3d-dtmax-table-degenerate.md |

## 3. 要点速查

- 涉及文件（标本 M3D_spherical_MG_25k）：
  `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L111-L112,L118,L124-L125`、`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newstate.r:L120-L132,L175-L178`、
  `FILELIST:L1-L5`、`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/beams_hybrid.r:L34-L36,L115-L117`、`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/nextdt.r:L26-L28`（均带
  `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/` 前缀，源码锚点见 frontmatter 与上表）。
- 这些坑在十个算例中同样存在（重复赋值/注释来自共同母本；beams_NIF.r 同构）。
- dtinit 双写中生效的是 20e-12；dtfactor 双写生效 1.5（它只是 nextdt 的放大上限，与 ctrl 的
  dtfactor=√0.5 缩小因子不是一回事，见 `knowledge/dt_engine.md` §7）。

## 4. 典型用法

排查"参数改了没生效"类问题的固定动作：

```bash
cd $MULTI3D_ROOT/cases/M3D_spherical_MG_25k
grep -n "struct(param, <要查的成员>" parameters.r   # 有几行？取最后一行
grep -n "energy\|MJ" beams_hybrid.r                  # 激光标称能量与日志口径
```

## 5. 与其他部分的耦合

| 方向 | 关联部分 | 关系 |
|---|---|---|
| 参数 | knowledge/case_anatomy.md §3 | parameters.r 全表 |
| 步长 | knowledge/dt_engine.md §2.4 | dtmax/dtghost 的消费位置 |
| 材料 | manual_zh §8 | 3D 表格式与 2D 不通用，不能直接搬 2D 材料函数 |

## 6. 常见错误

| 错误信息 | 原因 | 修复 |
|---|---|---|
| `CRASH BY ... negative volume` 反复出现在同一时刻 | 真死点（网格/物理），非偶发重试 | 加密网格或减小步长上限；参考手册 §11 |
| 2D 材料函数复制进 3D 算例编译通过但表读错 | 3D 用 MPQEOS/SNOP 表与声明式 material() | 用 26_EOSOPA 重新生成表（手册 §8.4） |

## 7. 已知陷阱 / 与文档的差异

本条目本身即陷阱索引；档案（现象级细节、复现与修复实录）见 `agent/pitfalls/` 同名文件，
由主 agent 按 2D 侧 pitfalls 的格式落盘。

## 8. 延伸阅读

- 相关条目：`knowledge/dt_engine.md`、`knowledge/case_anatomy.md`
- 手册：§4.8（newstate 与 Au/U 警告框）、§9.5（dtmax 判据 A）、§10（parameters 全表）

## 9. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建 | claude |
