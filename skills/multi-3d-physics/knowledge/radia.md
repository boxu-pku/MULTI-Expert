---
title: 辐射输运：new_radia 方向抽样、radia_std 扫掠与 26_Radia 库
skill: multi-3d-physics
category: internals
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L87-L277
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia_std.r:L45-L152
  - MULTI-3D.2026.2/r94/26_Radia/R26_transport.r:L2-L56
  - MULTI-3D.2026.2/r94/26_Radia/R26_order.r:L2-L58
  - MULTI-3D.2026.2/work/Au.info:L29-L49
  - MULTI-3D_manual_zh.pdf §7.4
doc_ref: "MULTI-3D_manual_zh.pdf §7.4, §15.1"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 辐射输运
  - 多群
  - Sn方向
  - 短特征
  - ngflag
---

# 辐射输运：new_radia 方向抽样、radia_std 扫掠与 26_Radia 库

> **TL;DR**：每步随机抽一个传播方向，把对称块镜像成整球后做逐群扫掠输运（二阶短特征+限制器），
> 沉积功率及其对 T 的导数回到对称块节点；ngflag=1 时 20 群按奇偶交替各解一半。辐射占总 CPU 约 70%。

## 1. 原理 / 设计动机

3D 没有固定的 $S_n$ 方向集，MULTI-3D 的折中是**每步一个随机方向 + 整球镜像 + 多步平均**
（手册 §7.4.3）：随机种子由步数决定（可重现），对称块用 `R26_radia_reflex` 镜成覆盖 $4\pi$ 的整球，
在整球上解完再按节点累加回对称块。方向权重 $4\pi/N$（$N$ = 48/8/16，对应 gclass octa/sec45/xyzsym）。
群结构由不透明度表给出（Au 表 20 群，边界 1-5000 eV，`MULTI-3D.2026.2/work/Au.info:L29-L49`，
与手册 §7.4.1 的表一致）；`load_opa_table` 可合并群。

## 2. 源码实际实现 / 权威定义

### 2.1 关键位置

| 功能 | 锚点 | 说明 |
|---|---|---|
| 镜像块 set_radia | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L5-L61` | 按 gclass 调 `R26_radia_reflex`（type: test/xyzsym/sec45）+ `R26_topo`；gridid 变化才重建 |
| 逐群物质量 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L117-L125` | fs/dfdts/volambdas（= mc*opacity，单元体积/自由程） |
| 奇偶群交替 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L131-L146` | ng=20 且 ngflag=1：奇数步解偶数组、偶数步解奇数组，源函数乘 2 |
| 随机方向种子 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L165-L166` | `srand(1e9 * frac(log(step+1.2356)))`，可重现 |
| 方向权重 48/8/16 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L172-L187` | solidang = 4π/N/方向数，intfactor = N |
| 方向循环与失败 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L204-L237` | radia_std 返回 `*` 记一次失败，连续 4 次整体返回 `*` |
| 归一化 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L243-L245` | depo/ddepo × solidang，int × intfactor × solidang |
| 辐射温度 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L251-L258` | $T_r = (|int|/4\sigma)^{1/4}$，$\sigma=1.0285\times10^{12}$ erg/s/cm2/eV4 |
| Tr 平滑 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L264-L265` | `radia_smooth`=5 步指数平均 |
| 质量加权混合 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L304-L315` | Planck/Rosseland/发射率按 `mass#i` 加权除 `mc` |
| 光学厚度组合 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L321-L323` | $x=\frac{2}{(\kappa_P+\kappa_R)\rho\ell}$，$\kappa=\frac{\kappa_R+x\kappa_P}{1+x}$；源码 $\ell = ((\#vol/9817)\cdot vol)^{1/3}$（注意含单元数因子，手册 §7.4.2 写的是 $(V/9817)^{1/3}$，不一致处见 §7） |
| 源函数 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L329-L339` | $F_k=\frac{\sigma}{\pi}(G_{k+1}-G_k)$，$\frac{dF_k}{dT}=\frac{4\sigma T^3}{\pi}(H_{k+1}-H_k)$，乘发射率 ε（L340-L343） |
| radia_std 主控 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia_std.r:L45-L152` | 控制字 `cntr1=2:1:0:0` L59-L61；投影面积 L67-L68；排序 L74-L81；逐群输运/沉积/导数 L92-L129 |
| R26_transport | `MULTI-3D.2026.2/r94/26_Radia/R26_transport.r:L2-L56` | control[1]=1 低阶（仅真空）/2 二阶；control[2]=1 负强度限制器（文档 L13-L17）；函数 L56 |
| R26_deposition | `MULTI-3D.2026.2/r94/26_Radia/R26_deposition.r:L2-L42` | 面强度 → 节点沉积功率 q（每单位立体角） |
| R26_derdepo | `MULTI-3D.2026.2/r94/26_Radia/R26_derdepo.r:L2-L49` | $\partial Q_i/\partial F_j$ 的对角近似 res.md |
| R26_order | `MULTI-3D.2026.2/r94/26_Radia/R26_order.r:L2-L58` | 依赖图排序；死锁时强行解一个单元并计数（unsol>0 → res.flag≠0）；依赖表由 R26_sortdep 生成（L418-L438） |
| R26_Planck | `MULTI-3D.2026.2/r94/26_Radia/R26_Planck.r:L17-L42` | 群边界归一 Planck 积分 G/H；nu 负值表示无穷 |
| R26_radia_reflex | `MULTI-3D.2026.2/r94/26_Radia/R26_radia_reflex.r:L2-L22` | 对称块 → 整球（1/48、1/16、1/8、1/2） |

### 2.2 核心代码片段

```r94
# MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L131-L146
    if(ng == 20 & ngflag){
        if(state.step%2){
            volambdas = volambdas[2:4:6:8:10:12:14:16:18:20];
            fs        = fs       [2:4:6:8:10:12:14:16:18:20];
            dfdts     = dfdts    [2:4:6:8:10:12:14:16:18:20];
        }
        else{
            volambdas = volambdas[1:3:5:7:9:11:13:15:17:19];
            fs        = fs       [1:3:5:7:9:11:13:15:17:19];
            dfdts     = dfdts    [1:3:5:7:9:11:13:15:17:19];
        }
        for(i = 1 ; i < #fs ; i = i + 1){
            fs#i        = 2 * fs#i;
            dfdts#i     = 2 * dfdts#i;
        }
    }
```

## 3. 要点速查

- 数据约定（手册 §15.1）：`tn` 面-节点（3 个）、`tc` 面-单元（2 个，法向从第一个指向第二个；0=真空，负=镜面）、
  `ct` 单元-面（第 i 个面对着节点 i）、`volambda` = V/自由程、`q` = 每单位立体角的节点沉积功率。
- 单位：fs 单位 erg/s/cm2/sr（灰度近似 $f=\sigma T^4/\pi$）；depo/ddepo 为"每单位立体角"，归一后为 erg/s 与 erg/s/eV。
- 20 群边界（eV）：1,10,50,100,150,250,400,550,700,900,1200,1600,2000,2200,2400,2600,2800,3100,3500,4000,5000
  （`MULTI-3D.2026.2/work/Au.info:L29-L49`）。
- 参数：`ng`=20、`ngflag`=1、`radia_smooth`=5、`tmin`=1e-6 eV
  （`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L86-L99`）。

## 4. 典型用法

- 改群数：换群表更少的材料表，或在 material.r 里 `reduce_opacity` 合并；ng 与表必须一致（否则 `nu tables differ`）。
- 提速：优先减 ng（灰体 1 群快 ~5 倍）或减单元数；改方向数 N 无入口（由 gclass 决定）。
- 判读日志：`radiation cells = 1.16054e+06`（24178×48 整球单元数）；`failed u = ...` 出现 1-3 次仍可继续。

## 5. 与其他部分的耦合

| 方向 | 关联部分 | 关系 |
|---|---|---|
| 上游 | thermo / load_opa_table | 温度、密度、ne 与逐群 Planck/Rosseland/eps |
| 几何 | `MULTI-3D.2026.2/r94/26_Radia/R26_radia_reflex.r:L2-L22` | 镜像整球 + `R26_radia_reflex_set` 随节点移动更新坐标（MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L152-L153） |
| 下游 | compute() SSI | depo*dt、ddepo 进 q/dq；tr 只用于输出诊断 |

## 6. 常见错误

| 错误信息 | 原因 | 修复 |
|---|---|---|
| `radiation transport failed` | radia_std 排序失败或连续 4 个方向失败 | 查网格畸变/最近改动；见 compute 的 radiacheck |
| `unsoported gclass ...`（MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L39） | state.gclass 不是 octa/xyzsym/sec45 | 换支持的对称类 |
| `nu tables differ` | 多材料群边界不一致 | 换同群表材料或合并到公共边界 |

## 7. 已知陷阱 / 与文档的差异

- `m3d-ngflag-odd-even-group-split.md`：单步结果带奇偶差异，靠小时间步平均。
- 待验证：限制器的具体实现（负强度置零/缩放的细节）只写进中文手册 §7.4.4，R26_transport 的 $$ 文档
  （`MULTI-3D.2026.2/r94/26_Radia/R26_transport.r:L16-L17`）仅注明"limiter to avoid negative intensities"，未展开；环依赖区域需迭代收敛
  的收敛策略同样未在 R26_order 文档中量化。
- 与手册不一致：光学厚度混合长度 $\ell$，源码 `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L321` 是 $((\#vol/9817)\cdot vol)^{1/3}$（含单元总数因子），
  手册 §7.4.2 为 $(V/9817)^{1/3}$；以源码为准。

## 8. 延伸阅读

- 手册 `MULTI-3D_manual_zh.pdf §7.4`（公式推导）、`§15.1`（函数参考）
- `overview.md`（compute 中的位置）、`heat_ssi.md`（depo/ddepo 的消费方式）

## 9. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（逐行对照 radia.r/radia_std.r/R26_*.r 核实；群边界取自 Au.info） | claude |
