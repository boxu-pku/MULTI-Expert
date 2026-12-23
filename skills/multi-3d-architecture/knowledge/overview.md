---
title: MULTI-3D.2026.2 是什么：定位、单位、目录与安装
skill: multi-3d-architecture
category: overview
source_anchors:
  - MULTI-3D.2026.2/INSTALL:L13-L15,L33,L41,L47-L48
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L47-L96
  - MULTI-3D.2026.2/r94/26_MULTI-3D.1/scripts/install_MULTI-3D.2026.2.sh:L128-L135,L154-L156,L164,L171,L177
  - MULTI-3D.2026.2/LICENCE:L1-L3
  - MULTI-3D_manual_zh.pdf §1.1
doc_ref: "MULTI-3D_manual_zh.pdf §1-§2, §14"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 架构
  - 目录结构
  - 安装
  - 单位
---

# MULTI-3D.2026.2 是什么：定位、单位、目录与安装

> **TL;DR**：MULTI-3D.2026.2 是 Rafael Ramis 的三维辐射流体程序的首个正式版（MIT 许可）：四面体非结构网格上
> 做 ICF 黑体腔模拟，只算一个对称块（球形腔 1/48、NIF 柱形腔 1/16），每步物理链 = 激光→拉氏流体→多群 Sn
> 辐射→电子热传导→SSI。发行包是"超集"：2D、1D 全家都在同一棵树里。

## 1. 原理 / 设计动机

2D 程序的轴对称假设挡住了两类问题：黑体腔的三维对称性（LEH 排布、光束错位）与内爆不稳定性。MULTI-3D
把网格换成四面体、辐射换成 20 群 Sn、激光换成真三维折射追踪，同时**利用靶的几何对称只算一个基本域**
（球形腔八面体对称 1/48，NIF 柱形腔 45° 扇区 1/16），把 3D 代价压回可算的范围（手册 §1.3、§6.4）。
时间循环从用户手里收归独立引擎 `25_dt_engine`，换来了失败重试与断点续算（见 `knowledge/dt_engine.md`）。

## 2. 源码实际实现 / 权威定义

### 2.1 关键位置

| 功能 | 锚点 | 说明 |
|---|---|---|
| 每步物理链 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L47-L96` | laser→hydro→radia→heat→SSI 五段，每段 cpu() 计时 |
| 安装四步 | `MULTI-3D.2026.2/INSTALL:L13-L15,L33,L41,L47-L48` | 取根目录→installer/main.sh→x.1.install 26_MULTI-3D.1→3D 专用安装脚本 |
| 3D 模块安装清单 | `MULTI-3D.2026.2/r94/26_MULTI-3D.1/scripts/install_MULTI-3D.2026.2.sh:L128-L135` | 24_ALE、25_dt_engine、25_grid2d/3d、26_corekit、26_Radia、heat-1.0 |
| 表生成/后处理/r24 | `MULTI-3D.2026.2/r94/26_MULTI-3D.1/scripts/install_MULTI-3D.2026.2.sh:L154-L156,L164,L171,L177` | 26_EOSOPA+mpqeos+snop、mpp26-2.2、26_M3DPPS、26_r24 |
| 许可证 | `MULTI-3D.2026.2/LICENCE:L1-L3` | Copyright (c) 2026 Rafael Ramis Abril，MIT |
| GUI 入口 | `MULTI-3D.2026.2/R94:L7-L20` | x.2.build ProgManager2025 并启动 |

### 2.2 核心代码/格式片段

```r94
# MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L47-L51
    cpu(<laser>);
    res_laser   = laser(specs, state, thermo, dt);
    state.int   = res_laser.int;
    state.depo  = res_laser.depo;
    ube         = ube + res_laser.depo * dt;
```
随后同文件 L57-L96 依次是 hydro（`r24_hydro_001`）、radia（`new_radia`）、heat、SSI；任一段检查失败即
返回 code=2，把"失败处理"交给引擎。

## 3. 要点速查

- **单位（CGS+eV）**：cm、s、erg、erg/s、eV、g/cm3；激光功率"1 TW"写 `1e19`，能量"1 MJ"写 `1e13`
  （手册 §0 约定页；源码例证 `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/beams_hybrid.r:L23-L28`
  中 `time*1.0e-09; power*1.0e19` 注释即 "convert to CGS units"）。
- **辐射**：20 群 Sn（`parameters.r` 中 `ng=20, ngflag=1`），方向每步随机抽样、对称块镜像成整球。
- **材料**：3D 自带算例只用了 DT、HDC、He、U、W（Au 已定义未用）；表由 26_EOSOPA 自动生成到 `work/`。
- **单进程单线程**：无 MPI/多线程，机时约 ∝ 单元数×群数（手册 §1.6 有十个算例的基准 CPU 表）。

### 与 1D/2D 的关系

MULTI-3D.2026.2 是**超集发行包**：`r94/` 里同时含完整 `m2d-*`（2D）与 `MULTI-IFE-2015`（1D），
`cases/` 含 22 个 M2D_* 与 4 个 2015* 算例。2026-12-22 对两棵树逐模块 diff 核实：46 个共享模块的 .r
源码逐字节一致，唯一例外是 m2d-core-9.1 的材料文件——MULTI-2D.2026.3 侧多出
Material_mig.r/Material_feos.r/Material_weikang.r 且 Material.r 内容不同（3D 侧只有 Material.r）；
此结论用文字记录，不打行号锚点。

### 3D 版尚无的物理（手册 §14.7"诚实的清单"）

聚变反应与 α 输运、电子-离子双温及弛豫、欧拉（固定网格）模式、重离子束、磁场、MPI 并行——这些仍在
2D/1D 中。3D 的 `compute()` 只含激光、流体、辐射、热传导与 SSI。

## 4. 典型用法

```bash
cd $MULTI3D_ROOT && ./INSTALL          # 一次性安装
cd $MULTI3D_ROOT/cases/M3D_spherical_turbo
./RUN                                                        # 编译 + 后台运行（先跑 turbo 检查安装）
```
命令行方式等价于 2D：`export MULTI=$MULTI3D_ROOT` 后用
`x.2.library` + `x.2.build multi3d`（算例 `RUN` 脚本 L1 与 L8 的两步）。

## 5. 目录结构（2026-12-22 实测）

| 位置 | 内容 |
|---|---|
| `INSTALL`、`R94`、`LICENCE`、`MULTI_manual.pdf` | 安装脚本、GUI 入口、MIT 许可、Ramis 英文手册 |
| `.s96_base` | 模块数据库（3D 条目见 `knowledge/modules.md`） |
| `archive/`、`installer/` | 模块 tar 原件与安装脚本 |
| `r94/` | 65 个已展开模块目录（手册 §1.5 写"67 个"，实测 65，见"已知陷阱"） |
| `work/` | 材料表（Au/DT....eos.data、.opa）、编辑器配置、mpp26_procedures |
| `cases/` | 10 个 M3D_*、22 个 M2D_*、4 个 2015* |
| `manual_zh/` | 中文手册 LaTeX 源与 `MULTI-3D_manual_zh.pdf`（已逐文件对照源码核实） |
| `r94/26_MULTI-3D.1/` | 3D 程序本体：安装脚本、算例 tar、英文手册 doc/、画廊 |

Ramis 英文手册在 `MULTI-3D.2026.2/r94/26_MULTI-3D.1/doc/`（与根目录 MULTI_manual.pdf 同源）。

## 6. 常见错误

| 错误信息 | 原因 | 修复 |
|---|---|---|
| `x.2.*: command not found` | 没设 MULTI/PATH | `export PATH=$PATH:$MULTI/r94/boot-3.2:.` |
| 安装中断后重跑卡住 | installer/ 残留 | 删 `installer/` 后重跑 `./INSTALL`（INSTALL L21-L27 只在缺目录时解包） |

## 7. 已知陷阱 / 与文档的差异

- 中文手册 §1.5 称 r94/ 下"67 个模块目录"，2026-12-22 `ls` 实测 **65** 个——以树为准。
- 手册 §3.3 称编译日志为 `klog`/`klog2`：3D 树的构建脚本与算例中均无该文件名引用，**待验证**；
  可确认的编译产物是 .c/.o/.t/D.h/lib.a（脚本证据见 `knowledge/modules.md`）。
- 十算例"只有三处不同"的说法不完全精确，见 `knowledge/case_anatomy.md` §7。

## 8. 延伸阅读

- 相关条目：`knowledge/case_anatomy.md`、`knowledge/modules.md`、`knowledge/dt_engine.md`
- 手册：§1（概述）、§2（安装）、§3（系统与 r94）、§14（2D→3D 对照）

## 9. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建 | claude |
