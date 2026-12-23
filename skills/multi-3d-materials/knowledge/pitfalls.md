---
title: 材料相关踩坑摘要 — 注释与实现不一致、重复赋值、群劈裂、经验修正
skill: multi-3d-materials
category: pitfalls
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newstate.r:L120-L126
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newstate.r:L175-L176
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L111-L112
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L124-L125
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L131-L146
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L213-L218
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L302-L303
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L60
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L74
doc_ref: "MULTI-3D_manual_zh.pdf §8"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 踩坑
  - zfactor
  - ngflag
  - 经验修正
  - 注释不一致
---

# 材料相关踩坑摘要

> **TL;DR**：3D 材料侧的四类高频坑：算例注释说 Au 实际用 U；parameters.r 同名参数重复赋值后者生效；ng=20 且 ngflag=1 时群按奇偶劈裂；zfactor/发射率开方是 Ramis 的经验修正不是物理定律。逐条实录见 `agent/pitfalls/` 对应文件。

## 1. 原理 / 设计动机

MULTI-3D 的材料参数大量依赖"约定 + 注释"而非强制校验：注释会过时、r94 的 struct 赋值允许
同名键覆盖、多群求解器为省机时做了群劈裂近似、电离度与发射率带手工 fudge。用算例前先过
本表，能省掉大部分"结果不像话"的排查时间。

## 2. 踩坑摘要表

| 现象 | 根因 | 处理 | 档案 |
|---|---|---|---|
| 找 Au 腔壁材料发现算例用的是 U | MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newstate.r:L120-L126 区域注释写 "hohlraum walls (Au)"（陈旧），L175-L176 实际 `material("U")`；Au 分支仍定义但 10 个算例未用 | 以 state.mat 为准；要看 Au 物性行为需自己把 `material("Au")` 放进列表 | `agent/pitfalls/m3d-newstate-comment-au-vs-uranium.md` |
| 调 dtinit/dtfactor 不生效、值对不上 | MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L111-L112 `dtinit` 赋值两次（10e-12、20e-12）、L124-L125 `dtfactor` 两次（1.2、1.5），后者覆盖前者 | 读参数时只认最后一次赋值；改参数删旧行 | `agent/pitfalls/m3d-parameters-duplicate-assignments.md` |
| 多群辐射收敛慢/单群步骤交替变化 | MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L131-L146：ng=20 且 ngflag=1 时按奇偶把 20 群劈成两组隔步求解，通量 ×2 补偿 | 属近似设计非 bug；不想劈裂置 ngflag=0（如 1G 算例） | `agent/pitfalls/m3d-ngflag-odd-even-group-split.md` |
| 换/混材料报 `nu tables differ (1)/(2)` | 各材料表群结构不一致：MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L213-L218 校验 #nufirst==#nu 且逐元素相等 | 用同一套 FG 群边界生成的表（1–5000 eV 20 群） | 本文件；`MULTI-3D_manual_zh.pdf §8` |
| 报 `opacity table for material X not loaded` | opamode=`<table>` 但 hook 里没有表：MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L302-L303 | load_opa_table 必须在首次 opa_material 前执行，且 `$MULTI/work/` 下有对应 .opa | 本文件；MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L147-L242 |
| 电离度比 MPQEOS 原始值低 | zfactor 经验乘子：Au 0.5（MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L60）、U 0.25（L74）、HDC/DT/W 1（L46、L88、L116），再经 zmin≥1 下限 | 换材料/换表必须复核 zfactor；勿默认为 1 | 本文件；`MULTI-3D_manual_zh.pdf §8` |
| He/DT 没有 .opa 文件 | 二者 opamode=`<free>`（L92、L106），用 Zeldovich–Raizer 自由—自由公式（L337-L346），eps=1 | 正常设计；不要给它们配 SNOP 表名 | 本文件 |
| HDC 表只有 40 个子表 | HDC 用 LTE（MULTI-3D.2026.2/r94/26_EOSOPA/generate_opacity_table.r:L204 EQ=0），无 EPS 子表，eps 恒 1 | 正常；Au/U/W 才有 EPS（60 个） | 本文件 |

## 3. 关键位置

| 功能 | 锚点 | 说明 |
|---|---|---|
| 区域注释（陈旧） | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newstate.r:L120-L126` | id=5 注释 Au |
| 实际材料表 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newstate.r:L175-L176` | U 是腔壁 |
| 重复赋值 1 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L111-L112` | dtinit |
| 重复赋值 2 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L124-L125` | dtfactor |
| 群劈裂 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L131-L146` | 奇偶两组、通量 ×2 |
| 群一致性校验 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L213-L218` | nu tables differ |
| 表未加载报错 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L302-L303` | not loaded |
| U 发射率开方 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L311-L324` | eps^0.5（低能半群） |

## 4. 典型用法（排查顺序）

1. 结果怪 → 先看 output 里 `loaded table`、`zfactor =`、`Reduced group boundaries` 三段回显
   （MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L180-L183、L383-L390、L235-L240）是否与预期材料/群结构一致。
2. 查 state.mat（MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newstate.r:L175-L176）而不是注释。
3. 查 parameters.r 是否有同名键重复赋值（`grep -n "struct(param, <名>" parameters.r`）。
4. 涉及 U/Au 的定量对比，记住 zfactor 与 eps 开方在起作用（MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L406、L311-L324）。

## 5. 与其他部分的耦合

| 方向 | 关联部分 | 关系 |
|---|---|---|
| 深入 | `agent/pitfalls/` 三个 m3d-* 文件 | 本表前三行的逐条实录（主 agent 维护） |
| 机制 | `knowledge/opacity_table.md` §5 | expo/eps 修正的机制细节 |
| 手册 | `MULTI-3D_manual_zh.pdf §8.2-§8.3` | zfactor 与发射率修正的正文说明 |

## 6. 常见错误

见 §2 摘要表（本文件的核心即错误对照）。

## 7. 已知陷阱 / 与文档的差异

- 中文手册 §8.1 材料表把 U 的 zfactor=0.25、Au 0.5 写入正文，与源码一致；但手册未提
  W 的 zfactor=1 与 He 的 zfactor 未定义（`*`，理想气体分支不用 z）——用 He 时别读 m.zfactor。
- 三个 `agent/pitfalls/m3d-*.md` 实录文件由主 agent 落盘；在本表落成时若尚不存在，以
  上述源码锚点为准。

## 8. 延伸阅读

- `knowledge/overview.md` §7（2D 表不通用）、`knowledge/pitfalls.md`（本文件）
- `MULTI-3D_manual_zh.pdf §8`（材料、物态方程与不透明度全章）

## 9. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建 | claude |
