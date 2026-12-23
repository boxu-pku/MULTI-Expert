---
title: MULTI-3D 十个基准算例总览
skill: multi-3d-case-runner
category: overview
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_turbo/RUN:L1-L14
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L86-L87
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L105-L105
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L131-L132
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/grid_hybrid.r:L75-L80
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/beams_hybrid.r:L34-L36
  - manual_zh/chapters/ch13_cases.tex §13.1
  - manual_zh/chapters/ch13_cases.tex §13.2
  - manual_zh/chapters/ch13_cases.tex §13.4
doc_ref: "manual_zh/chapters/ch13_cases.tex §13"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 算例总表
  - 靶型
  - 运行顺序
  - 分辨率阶梯
---

# MULTI-3D 十个基准算例总览

> **TL;DR**：十个 `M3D_*` 算例全部围绕两类黑体腔（hybrid 球形腔 / NIF 柱形腔），构成
> "turbo 安装检查 → 25k 灰体/多群 → 高分辨率生产" 的阶梯；任意两算例的差别只在
> `parameters.r`、`grid_*.r`、`beams_*.r` 三个文件里。

## 1. 原理 / 设计动机

MULTI-3D 是 Ramis 的三维辐射流体程序（ICF 黑体腔 + 靶丸，非结构四面体网格）。
十个自带算例按两条维度铺开：靶型（球形腔 1/48 对称块 vs NIF 柱形腔 1/16 扇区）与
分辨率/物理保真度（灰体 turbo → 25k 灰体 → 20 群 25k → 60k/130k/140k/316k）。
小算例用于验证安装与练习流程，大算例用于物理分析；选哪个取决于目的而不是"越大越好"。

## 2. 源码实际实现

### 2.1 算例总表

"网格"列给出 `grid_*.r` 修改区的 `na×nb` 与 `dr`（单位 cm）；"CPU"列取自 Ramis 手册
（Intel Xeon Gold 6248 节点，见 `manual_zh/chapters/ch13_cases.tex` §13.1 表），
普通工作站约为其 2 倍（2026-12-21 实测：本机 1G_25k 全程 1592 s CPU，手册 734 s）。

| 算例 | 靶 | ng/ngflag | 网格修改区 | 激光标称 | 时长 times | dtghost | CPU 手册 (s) |
|---|---|---|---|---|---|---|---|
| M3D_spherical_turbo | 球形 | 1/0 | `MULTI-3D.2026.2/cases/M3D_spherical_turbo/grid_hybrid.r:L75-L80`（8×8，dr 注释掉 → 基值 0.06） | 3.0 MJ | 0–5 ns | 4 | 120.75 |
| M3D_spherical_1G_25k | 球形 | 1/0 | 同上 | 3.0 MJ | 0–10 ns | 0.04 | 734.19 |
| M3D_spherical_MG_25k | 球形 | 20/1 | 同上 | 3.0 MJ | 0–10 ns | 0.04 | 2003 |
| M3D_spherical_MG_60k | 球形 | 20/1 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_60k/grid_hybrid.r:L75-L80`（12×12，0.03） | 3.5 MJ | 0–10 ns | 0.04 | 5560 |
| M3D_spherical_MG_130k | 球形 | 20/1 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_130k/grid_hybrid.r:L75-L84`（12×16，0.015） | 3.5 MJ，光斑 0.1 cm，1e5 光线 | 0–10 ns | 0.04 | 14406 |
| M3D_hybrid_MG_130k | 球形 | 20/1 | `MULTI-3D.2026.2/cases/M3D_hybrid_MG_130k/grid_hybrid.r:L75-L85` + `L107`（extmin 0.05） | 3.5 MJ，5–6 ns 混入轴向束 | 0–10 ns | 0.04 | 15794 |
| M3D_NIF_turbo | NIF | 1/0 | 无修改区（基值 6×8，0.06，`MULTI-3D.2026.2/cases/M3D_NIF_turbo/grid_NIF.r:L44-L45`） | 2.05 MJ | 0–4 ns | 1e12 | 54.92 |
| M3D_NIF_MG_25k | NIF | 20/1 | 无修改区（基值 6×8，0.06） | 2.05 MJ，equnbal=0.4 | 0–11 ns | 0.04 | 714 |
| M3D_NIF_MG_140k | NIF | 20/1 | `MULTI-3D.2026.2/cases/M3D_NIF_MG_140k/grid_NIF.r:L72-L77`（12×16，0.03） | 2.05 MJ | 0–11 ns | 0.04 | 7291 |
| M3D_NIF_MG_316k | NIF | 20/1 | `MULTI-3D.2026.2/cases/M3D_NIF_MG_316k/grid_NIF.r:L72-L79`（18×24，0.02） | 2.05 MJ | 0–11 ns | 0.04 | 30282 |

参数行号（球形族六个算例相同）：`master` 在 `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L21`，`ng`/`ngflag` 在
`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L86-L87`，`dtghost` 在 `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L105`，`times` 在
`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L131-L132`（`times1 = (0 ... 100)/100*1e-08` 即 0–10 ns、每 0.1 ns 一帧；
turbo 为 `(0 ... 50)`，NIF turbo 为 `(0 ... 40)`，NIF MG 族为 `(0 ... 110)`）。
注意 NIF 的三个 MG 算例 `parameters.r` 里**没有** `master` 行（也没有 `dtinit` 行，
行号整体前移）：`ng`/`ngflag` 在 L80-L81、`expo` 在 L82、`dtghost` 在 L100、
`times` 在 L118-L119；它们的 `Laser.r` 直接调用 `beams_NIF()`，不走 master 分派。
`dtghost` 是步长控制的鬼能量占比阈值（见 `../knowledge/monitoring_restart.md`）：
turbo 把它设成 4（球）/1e12（NIF），等效关闭判据 B，所以步数少、跑得快，仅供安装检查。

### 2.2 两类靶的几何要点

- **NIF 柱形腔（1/16 扇区）**：腔长 1.124 cm、半径 0.32 cm、两端 LEH 半径 0.155 cm、
  壁材料 U；48 个四极束中 5 束落在扇区内（外锥 50° 两个半束、44.5° 一个整束、
  内锥 30°/23° 各一个半束），内锥两束按 `equnbal = 0.4` 调功率
  （`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/beams_NIF.r:L50`，乘法在 `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/beams_NIF.r:L105` 与 `L114`），模拟发次里的光束不平衡。
- **球形腔（1/48 对称块）**：半径 0.561 cm 的球腔，六个 LEH 沿坐标轴（半径 0.160 cm，
  LEH 环半径 0.220 cm）；每块只有两个 30° 入射半束（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/beams_hybrid.r:L83-L86`），
  合计一个四极束功率。`M3D_hybrid_MG_130k` 额外有一束沿 -z 的大光斑"混合束"
  （`fwhm` 0.25 cm、`frac` = 0.75，`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/beams_hybrid.r:L101-L104`），5–6 ns 之间
  30° 光束线性关小、轴向束渐起（mask 表在 `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/beams_hybrid.r:L43-L44`），
  6 ns 后完全由轴向束驱动。

### 2.3 算例间的差异只在三个文件（diff -r 实测，2026-12-22）

- 球形族五算例（turbo/1G_25k/MG_25k/MG_60k/MG_130k/hybrid_MG_130k）：
  turbo vs 1G_25k 只差 `parameters.r`（ng/ngflag/dtghost/times）；
  MG_25k vs MG_60k 差 `beams_hybrid.r`（L36 归一能量 3e13→3.5e13）+ `grid_hybrid.r`
  （L75-L80 8×8→12×12）；MG_25k vs MG_130k 差 `beams_hybrid.r`（L36/L56/L61）+
  `grid_hybrid.r`（L75-L85、L102→L107）；MG_25k vs hybrid_MG_130k 差同样两文件
  （beams 增加 mask 渐变、beamH、beams 列表三束）。
- NIF 族：MG_25k vs MG_140k/316k 只差 `grid_NIF.r`；NIF_turbo 与 NIF_MG_25k 差 9 个
  文件（turbo 是老一代配置，含 master 分派版 `Laser.r`）——不要拿 NIF_turbo 当
  NIF MG 算例的母本改。
- 十个目录的 `RUN`（md5 全同，`RUN:L1-L14`）、`DEPENDENCES`（8 个模块）、
  `FILELIST`（5 行）逐字相同。

### 2.4 核心代码/格式片段：激光能量归一（所有算例改能量的地方）

```r94
# MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/beams_hybrid.r:L34-L36
    energy = sum((cut_first(power) + cut_last(power)) *
                 (cut_first(time)  - cut_last(time))) / 2;
    power = power/energy[#energy]*3e+13;
# ↑ 梯形积分得脉冲能量后整体归一；3e+13 erg = 3.0 MJ（每对称块再除 48/2 份）
```

## 3. 要点速查

- **每个对称块注入能量** = 标称能量/48（球形）或 /16×5 束（NIF 扇区）；
  球形 3.0 MJ 时块内 62.50 kJ（2026-12-21 实测与归一构造一致）。
- **输出帧数 = times 的元素个数**（球形 101 帧、NIF MG 111 帧），对应 101/111 个
  `B<时间>` 文件与同名目录。
- **模拟结束时刻 = max(times)**：1G_25k 实测最后一步 t=1.01575e-08（470 步）。
- 20 群算例全部 `ngflag=1`（奇偶群交替，省约一半辐射机时）。

## 4. 典型用法

推荐运行顺序（手册 ch13 §13.3；详细命令见 `../recipes/first_3d_case.md`）：

```bash
export MULTI=$MULTI3D_ROOT
export PATH=$PATH:$MULTI/r94/boot-3.2:.
cd $MULTI/work && ./Manager2015 RUN $MULTI/cases/M3D_spherical_turbo      # 1 安装检查
./Manager2015 RUN $MULTI/cases/M3D_spherical_1G_25k                       # 2 第一次完整计算
./Manager2015 RUN $MULTI/cases/M3D_spherical_MG_25k                       # 3 多群验证
# 4 分辨率收敛（60k→130k 或 140k→316k）放批处理节点
```

## 5. 与其他部分的耦合

| 方向 | 关联部分 | 关系 |
|---|---|---|
| 上游 | `r94/25_dt_engine`、`r94/CaseManager-1.1` | 引擎与 Manager 消费每个算例目录的 `*.r`/`RUN`/`FILELIST` |
| 上游 | `work/` 材料表 | `material.r` 从 `work/` 加载 EOS/不透明度表 |
| 下游 | `B<时间>`、`<时间>.d`、`output.csv` | 后处理（multi-3d-postproc / GUI scanoutput）消费 |
| 侧向 | `../recipes/customize_case.md` | 新算例 = 复制最接近的算例改三处 |

## 6. 常见错误

| 错误 | 原因 | 修复 |
|---|---|---|
| 改了能量但结果没变 | 改的是另一套靶的 `beams_NIF.r`/`beams_hybrid.r` | `master`（或算例族）决定用哪套 beams 文件 |
| NIF 算例找不到 master | NIF MG 族 `parameters.r` 无 `master` 行 | 直接改 `grid_NIF.r`/`beams_NIF.r`，别加 master |
| 复制算例后 Manager 拒绝 | 复制来的 `ktag` 残留 | 先 `rm ktag` 再 CLEAR/RUN |

## 7. 已知陷阱 / 与文档的差异

- NIF_turbo 与 NIF_MG 族差异大（9 个文件），选母本时避开，见 §2.3。
- 其余见 `../knowledge/pitfalls.md` 摘要表。

## 8. 延伸阅读

- 运行流程：`../knowledge/run_protocol.md`；监控/续算：`../knowledge/monitoring_restart.md`
- 排错：`../knowledge/troubleshooting.md`；真实运行记录：`../examples/spherical_1G_25k_run.md`
- 手册章节：`manual_zh/chapters/ch13_cases.tex` §13.1–13.4（编译后即 MULTI-3D_manual_zh.pdf 第 13 章）

## 9. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（总表数值对照十个 parameters.r/grid/beams 逐个 grep 核实） | claude |
