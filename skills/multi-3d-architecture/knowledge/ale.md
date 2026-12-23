---
title: ALE 重映：时间窗口、SALE 重分区与 FBF 守恒投影
skill: multi-3d-architecture
category: internals
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L49-L51,L57-L58,L65
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/project.r:L18-L21,L60-L124
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/project.r:L136-L205,L219-L226
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/project.r:L304-L321
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newgrid.r:L16-L71
  - MULTI-3D.2026.2/r94/24_ALE/ALE24_Geo3D_001.r:L69-L93
  - MULTI-3D.2026.2/r94/26_corekit/m3d_FBF_main_001.r:L32-L80
doc_ref: "MULTI-3D_manual_zh.pdf §6.6"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - ALE
  - 重映
  - FBF
  - project
---

# ALE 重映：时间窗口、SALE 重分区与 FBF 守恒投影

> **TL;DR**：拉格朗日算到 2 ns 后、9 ns 前，每个段末把状态守恒重映到重新分区的网格上：
> newgrid（G3D_SALE1_coord 重定节点）→ ALE24_Geo3D_001（四面体求交）→ m3d_FBF_main_001
> （FBF 通量限制重映），最后重施对称面边界。只切一次 A→B，之后在 B 上"原地"重分区。

## 1. 原理 / 设计动机

纯拉格朗日网格在内爆中后期严重扭曲（负体积即 CRASH）。MULTI-3D 的折中是"拉格朗日 + 周期性重映"：
节点由 SALE 方案按质量重新布位（连接关系不变），状态量用二阶 FBF 通量法搬运并加限制器，保证守恒且
不产生新极值。时间窗口 [aleon, aleoff] 之外 project 直接原样返回（手册 §6.6）。

## 2. 源码实际实现 / 权威定义

### 2.1 关键位置

| 功能 | 锚点 | 说明 |
|---|---|---|
| 时间窗口判断 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/project.r:L18-L21` | `t<aleon \|\| t>aleoff` → "no projection" |
| 窗口/投影参数 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L49-L51,L57-L58,L65` | corder=2/norder=1/niter=3、aleon=2e-9/aleoff=9e-9、rhomin=1e-12 |
| newgrid 重分区 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newgrid.r:L16-L71` | L59 调 G3D_SALE1_coord 得新坐标；L69 置 gridid=2 |
| SALE 数据/坐标 | `MULTI-3D.2026.2/r94/25_grid3d/G3D_SALE1.r:L71-L90,L274-L292` | 分层字段；按质量重布节点的参数 ncore/extmin/zonpar/zonarea |
| 几何求交 | `MULTI-3D.2026.2/r94/24_ALE/ALE24_Geo3D_001.r:L69-L93` | 返回 V/i/j/ind/fac；MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/project.r:L94 调用 |
| FBF 主控 | `MULTI-3D.2026.2/r94/26_corekit/m3d_FBF_main_001.r:L32-L80` | MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/project.r:L112-L117 传入 corder/niter/norder/rhomin |
| 被重映变量 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/project.r:L136-L205` | convert() 打包 mass/vx,vy,vz/etotal/te/ge + 诊断 tr/depo/int |
| pack 结构 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/project.r:L219-L226` | type(<mass>/<cell>/<node>)/lim/data |
| 重映后边界 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/project.r:L304-L321` | boundary() 重新投影到对称面 |
| 边界数据来源 | `MULTI-3D.2026.2/r94/26_corekit/m3d_hydro_boundary_001.r:L2-L14` | bi/bv/bl/bp 的定义 |

### 2.2 project_values 的五步

```r94
# MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/project.r:L94
    aux    = ALE24_Geo3D_001(cn1, r1, cn2, r2, *);
```
① 由新旧 cn/r 构造 grida/gridb（cn/np/vol/wg，L66-L84）；② ALE24_Geo3D_001 求交得重叠体积与插值
系数（L94-L100）；③ convert(state1) 打包变量（L106）；④ m3d_FBF_main_001 守恒投影（L112-L117）；
⑤ extract 回填 state2 并重施对称面（L123、L259 调 boundary）。

### 2.3 被重映的变量（convert，L189-L202）

mass（守恒基准）、各材料质量、三个速度分量、etotal（内能+动能，重映后按新动能减回）、te、ge 带
限制器（lim=1）；tr/depo/int 无限制（lim=0，仅诊断/平滑用）。负密度由 rhomin 兜底（extract 置零 +
rhomin，手册 §6.6 表）。

### 2.4 流体侧的对称面边界数据

new_hydro 的 sethydro 把 `m3d_hydro_boundary_001` 的结果挂进 specs.hydro
（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/new_hydro.r:L44-L68`）：
bi（边界节点号，0 起）、bv（面/棱法向）、bl/bp（面/棱约束标志）。重映后的 boundary()
（MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/project.r:L304-L321）用同一组数据把速度投影回对称面：法向分量清零、切向保留。

## 3. 要点速查

| 参数 | 出厂值 | 作用 |
|---|---|---|
| aleon / aleoff | 2 ns / 9 ns | 重映时间窗（想算更久须同步改 times/激光表，见手册 §10） |
| corder | 2 | 单元量：0 一阶、1 二阶无限流、2 二阶带限制器 |
| norder | 1 | 节点量预插值阶数 |
| niter | 3 | 节点单调再分配迭代次数 |
| rhomin | 1e-12 | 密度下限 |
| extmin/zonpar/zonarea | 0.15/1.0/1.0 | 写进 solid3dA/B（grid_*.r），传给 G3D_SALE1_coord |

每段（10 步）结束调用一次 project；2-9 ns 间每段都重映（本机 1G 算例 10 ns 共 31 次、耗 CPU 约 2%，
手册 §6.6 notebox）。第一次 project 把 gridid 从 1 切到 2，之后 newgrid 里 gridid==2 分支用 solid3dB
"原地"重分区（MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newgrid.r:L31-L41）。

## 4. 典型用法

```bash
grep -c "project to a new grid" output    # 重映次数
grep -m2 "no projection" output           # 窗口外的段末日志
```
关掉 ALE：把 User.r 里 `struct(ctrl, <project>, 'project(2)')` 一行删掉或置 `*`（segment 里
`?specs.ctrl.project` 判存在，MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L261-L263）。

## 5. 与其他部分的耦合

| 方向 | 关联部分 | 关系 |
|---|---|---|
| 触发 | 25_dt_engine segment | 段末成功且未结束时调用 |
| 网格 | 25_grid3d G3D_SALE1_*、grid_*.r 生成的 solid3dA/B | 重分区坐标与分层信息 |
| 几何/投影 | 24_ALE、26_corekit | 求交与 FBF |
| 下游 | new_hydro/specs.hydro、compute | 新拓扑与边界供后续步流体 |

## 6. 常见错误

| 现象 | 原因 | 处理 |
|---|---|---|
| 改 aleoff 后后期无重映 | times/aleoff/激光表不一致 | 三者一起改（手册 §10 差异表） |
| 重映后速度不垂直于对称面 | hydro 未随 gridid 重建 | 检查 new_hydro 的 gridid 判断与 specs.hydro 残留 |

## 7. 已知陷阱 / 与文档的差异

- aleon/aleoff 的取法 Ramis 未解释，属经验窗口（手册 §6.6 原话）。
- grid_NIF.r 的 numB 块里 it1/it2 误写到 numA 上（`struct(numA, <it1>, ...)`，M3D_NIF 基准文件
  L63-L64）——两套网格该参数相同故无影响，属源码小瑕疵。

## 8. 延伸阅读

- 相关条目：`knowledge/grid_symmetry.md`、`knowledge/dt_engine.md`
- 手册：§6.6（ALE 重映）、§15（ALE24_*/FBF* 函数签名）；推导文档 `r94/26_corekit/r24code/r24_FBF.pdf`

## 9. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建 | claude |
