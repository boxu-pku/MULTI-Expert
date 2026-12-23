---
title: 网格生成与对称块：solid3dA/B、gclass 与分辨率阶梯
skill: multi-3d-architecture
category: internals
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/grid_hybrid.r:L16-L46
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/grid_hybrid.r:L75-L105
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newstate.r:L95-L114
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L172-L187
  - MULTI-3D.2026.2/r94/26_Radia/R26_radia_reflex.r:L2-L22
  - MULTI-3D.2026.2/r94/25_grid3d/target_hybrid.r:L120-L136
doc_ref: "MULTI-3D_manual_zh.pdf §6"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 网格
  - 对称性
  - 四面体
  - 分辨率
---

# 网格生成与对称块

> **TL;DR**：每个算例先由 grid_*.r 生成两套四面体网格写盘——solid3dA（拉氏阶段，gridid=1）与
> solid3dB（ALE 阶段，gridid=2）。做法是"二维 45° 截面 → 旋转/拉伸成四面体 → 附 ALE 分层数据"，
> 只算一个对称块：球形腔 octa=1/48，NIF 柱形腔 sec45=1/16。

## 1. 原理 / 设计动机

三维网格若直接在 3D 里剖分，质量控制极难。MULTI-3D 把问题降维：在 $(z,y)$ 平面画 45° 扇形的三角形
网格（malla 格式），再把每个三角形柱按方位分层数旋转/拉伸成四面体并迭代消除畸形柱（日志
`iterations = N`）。对称性则把计算域压到基本域，流体/激光/辐射三处共用同一组对称面（手册 §6.4）。

## 2. 源码实际实现 / 权威定义

### 2.1 关键位置

| 功能 | 锚点 | 说明 |
|---|---|---|
| 两套网格的生成与写盘 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/grid_hybrid.r:L89-L105` | grid2d_hyper→target005→G3D_SALE1_data→sgraba("solid3dA/B") |
| 网格选择 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newstate.r:L49-L62,L68,L83` | master 选 grid_*；载入 solid3dA；gridid=1 |
| phys（球形腔/NIF） | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/grid_hybrid.r:L16-L23`；`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/grid_NIF.r:L16-L24` | rH/rL/rC0-rC2/wt、hH/rB 等 |
| num（球形腔） | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/grid_hybrid.r:L29-L46`（numA）、L52-L69（numB） | dr/rcore/hm/层厚/na/nb/divm |
| num（NIF） | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/grid_NIF.r:L30-L45`（numA）、L51-L66（numB） | rI1 代替 rcore，it1/it2 代替 ct1/ct2 |
| "修改区" | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/grid_hybrid.r:L75-L80`；NIF 变体在 Generate grids 前插"Modified grids"块（如 MULTI-3D.2026.2/cases/M3D_NIF_MG_316k/grid_NIF.r:L68-L80） | 各算例分辨率差异全在这几行 |
| 对称面系数 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newstate.r:L95-L114` | octa/sec45/xyzsym 三组 (a,b,c,d) |
| 辐射方向权重 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L172-L187` | 4π/48、4π/8、4π/16 |
| 镜像成整球 | `MULTI-3D.2026.2/r94/26_Radia/R26_radia_reflex.r:L2-L22` | 五种 type 及占比 |
| 球形腔旋转拉伸 | `MULTI-3D.2026.2/r94/25_grid3d/target_hybrid.r:L120-L136` | target005 文档（45° 旋转+迭代） |
| NIF 旋转拉伸 | `MULTI-3D.2026.2/r94/25_grid3d/target_nif_1.r:L135` | target004（ORDER_BY_ANGLE 先按极角排序） |
| 通用拉伸 | `MULTI-3D.2026.2/r94/25_grid3d/G3D_extrude.r:L20-L33` | 每个二维节点 nz[i] 层 |

### 2.2 生成三步与对称面

```r94
# MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/grid_hybrid.r:L89-L96
    ma = grid2d_hyper(phys,numA);
    solid3dA = target005(ma, phys, numA);
    solid3dA = G3D_SALE1_data(solid3dA, rmin, rmax);
    struct(solid3dA, <ncore>,   numA.na);
    struct(solid3dA, <extmin>,  0.15);
    struct(solid3dA, <zonpar>,  1.0);
    struct(solid3dA, <zonarea>, 1.0);
    sgraba("solid3dA",solid3dA);
```
L98-L105 对 numB 重复并写 solid3dB。gridid 与文件名的对应见 `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L19-L20`
（gridid==1→"solid3dA"，gridid==2→"solid3dB"）。对称面（r94， planes 每面 4 个数）：

```r94
# MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newstate.r:L97-L100
   if(state.gclass == <octa>){
      one      = double(1);
      a        = 1/sqrt(double(2));
      planes   = [one:0:0:0, -a:a:0:0, 0:-a:a:0 ];
```
octa = x=0、y=x、z=y（1/48）；sec45 = x=0、y=x、z=0（1/16）；xyzsym = 三坐标面（1/8，备用）。
gclass 的判定与权重汇总：流体边界（m3d_hydro_boundary_001）、激光反射（splanes）、辐射镜像
（R26_radia_reflex，type=<test> 即 octa 的 1/48 域）三处共用。

## 3. 要点速查：十算例分辨率阶梯（2026-12-22 逐个 grep 修改区核实）

| 算例 | 网格文件 | na | nb | dr (cm) | 备注 |
|---|---|---|---|---|---|
| M3D_spherical_turbo | grid_hybrid | 8 | 8 | 0.06（未改） | 灰体、dtghost=4 |
| M3D_spherical_1G_25k | grid_hybrid | 8 | 8 | 0.06（未改） | 灰体 |
| M3D_spherical_MG_25k | grid_hybrid | 8 | 8 | 0.06（未改） | 20 群 |
| M3D_spherical_MG_60k | grid_hybrid | 12 | 12 | 0.03 | |
| M3D_spherical_MG_130k | grid_hybrid | 12 | 16 | 0.015 | wa1/wa2/ct1/ct2=dr，numB.wa2=dr |
| M3D_hybrid_MG_130k | grid_hybrid | 12 | 16 | 0.015 | 同上 + 混合光束 |
| M3D_NIF_turbo | grid_NIF | 6 | 8 | 0.06 | 基准值，无修改块 |
| M3D_NIF_MG_25k | grid_NIF | 6 | 8 | 0.06 | 基准值，无修改块 |
| M3D_NIF_MG_140k | grid_NIF | 12 | 16 | 0.03 | numB.wa2=0.01 |
| M3D_NIF_MG_316k | grid_NIF | 18 | 24 | 0.02 | numA.wa1=wa2=0.015，numB.wa2=0.01 |

与手册 §6.5 表完全一致。四面体数：球形 25k 网格 A/B = 24178/25747（手册 §6.5；单元数日志行
`solid3dA cells = %g` 打印于 grid_*.r 末尾诊断段）。

## 4. 典型用法

想改分辨率只动"修改区"三行；想改靶尺寸动 phys 后必须同步检查 newstate.r 的 rA/rB/zLEH/0.155、
beams_*.r 的瞄准点与 26_M3DPPS 里硬编码半径（手册 §6.7 给出完整清单与放大 10% 的示例）。

## 5. 与其他部分的耦合

| 方向 | 关联部分 | 关系 |
|---|---|---|
| 上游 | 25_grid2d、25_grid3d | grid2d_hyper/nif、target004/005、G3D_SALE1_data |
| 下游 | newstate（读 solid3dA）、newgrid/ALE（读两套）、radia（镜像） | 全部经 sgraba 文件交接 |
| 对称面 | new_hydro（边界）、Laser（反射）、radia（镜像） | planes 一处定义三处消费 |

## 6. 常见错误

| 错误信息 | 原因 | 修复 |
|---|---|---|
| `unsupported gclass <xxx>` | planes 与 gclass 不配套 | 只用 octa/sec45（xyzsym 需配 xyzsym 网格） |
| 改了 na/nb 但单元数没变 | 改在未用的 grid_*.r 里 | 先确认 parameters.r 的 master 用哪套网格 |

## 7. 已知陷阱 / 与文档的差异

- 算例同时携带 grid_hybrid.r 与 grid_NIF.r，只有与 master 匹配的那个生效；grep "Modifications" 时
  可能命中未使用的那份（M3D_NIF_MG_316k 的"修改区"在其 grid_NIF.r 的 "Modified grids" 块）。
- 手册 §6.2 的 num 表说 na 是"靶丸核心区的方位分数"、nb 是"最大方位分割数"，与 grid_*.r 注释一致。

## 8. 延伸阅读

- 相关条目：`knowledge/ale.md`（solid3dB 上的重分区）、`knowledge/case_anatomy.md`（newstate）
- 手册：§6 全章（§6.4 对称块、§6.5 分辨率阶梯、§6.7 修改几何）

## 9. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建 | claude |
