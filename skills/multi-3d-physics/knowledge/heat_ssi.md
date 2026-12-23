---
title: 电子热传导与 SSI：flux 限流、heat_matrix、R26_SSI 牛顿迭代与鬼能量
skill: multi-3d-physics
category: internals
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L336-L395
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L410-L483
  - MULTI-3D.2026.2/r94/26_Radia/R26_SSI.r:L2-L15
  - MULTI-3D.2026.2/r94/heat-1.0/heat.r:L1-L15
  - MULTI-3D_manual_zh.pdf §5.7
doc_ref: "MULTI-3D_manual_zh.pdf §5.7, §7.5"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 热传导
  - SSI
  - flux限制器
  - 鬼能量
  - Spitzer-Braginskii
---

# 电子热传导与 SSI：限流、heat_matrix、R26_SSI 牛顿迭代与鬼能量

> **TL;DR**：`heat()` 用 Spitzer–Braginskii 热导率加自由流通量限流（flf=0.05），经 heat_matrix/heat_classical
> 算节点沉积功率与导数；`ssi()` 解半隐式方程 $aT' + bT'^\gamma = c$ 得新温度，压掉的部分记入鬼能量 ge。

## 1. 原理 / 设计动机

辐射与热传导的隐式部分若直接解大矩阵太贵，MULTI-3D 用 SSI（semi-implicit）折中：
节点能量方程中只保留 $\partial q/\partial T$ 的**对角**项做隐式线性化，整理成每个节点独立的一元方程
$aT' + bT'^\gamma = c$ 用牛顿迭代解（手册 §5.7）。为防止温度暴跌产生负内能，温度跌幅超
`ssi_trunc` 的"问题节点"被截断，截掉的能量不丢——记入节点鬼能量 `ge`，后续步按比例 $\beta$ 逐步释放，
并把问题节点的鬼能量按比例分摊给其余节点。热传导侧则用经典 Spitzer–Braginskii 热导率乘
$q_{\max}/(q_{\max}+q)$ 限流因子压低自由流超限的热流。

## 2. 源码实际实现 / 权威定义

### 2.1 关键位置

| 功能 | 锚点 | 说明 |
|---|---|---|
| heat() 主体 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L336-L395` | 取 kappa/ne/te → qmax → 压低 kappa → matrix → deposition |
| 通量上限 qmax | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L355-L359` | $kT=\max(T,0.02\,\mathrm{eV})\cdot1.6022\times10^{-12}$ erg，$v_e=\sqrt{kT/m_e}$，$q_{\max}=flf\,v_e n_e kT$（erg/s/cm2） |
| 热导率压低 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L373` | `kappa *= qmax/(qmax+qold)`，qold=|∇T|·kappa |
| Spitzer–Braginskii kappa | `MULTI-3D.2026.2/r94/26_corekit/r24_plasma_001.r:L133-L141` | `r24_heat_kappa_001(Z,T,n,kappa)`，输出 erg/s/cm/eV；公式源 `MULTI-3D.2026.2/r94/26_corekit/r24code/r24_plasma_001.tex:L247-L270` |
| heat_matrix | `MULTI-3D.2026.2/r94/heat-1.0/heat.r:L1-L15` | 每单元 4x4 几何矩阵 $M_{ij}=-\mathbf{A}_i\cdot\mathbf{A}_j/(9V)$，压缩存 7 个数；调用在 MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L379 |
| heat_classical | `MULTI-3D.2026.2/r94/heat-1.0/heat.r:L89-L107` | $\delta Q_i=\kappa\sum_j M_{ij}(T_j-T_0)$ 与对角导数 $\kappa M_{ii}$；调用在 MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L385 |
| SSI 系数 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L40-L43` | alpha=1、beta=0.5、gamma=4、ssi_trunc=0.5（flf=0.05 在 L93） |
| ssi() 主体 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L410-L483` | a/b/c L436-L439；温度截断 L445-L446；鬼能量更新与分摊 L452-L463；单元内能 L469-L470 |
| R26_SSI 牛顿迭代 | `MULTI-3D.2026.2/r94/26_Radia/R26_SSI.r:L2-L15` | 解 $a t + b t^n = c$（err=1e-6；要求 a≥0、b≥0、n>1；c≤0 返回 t=0） |
| 输出读法 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L480-L481` | ssi_pnodes=#ind（问题节点数）、ssi_penerg=ge2（被清零分摊的鬼能量，erg）；进 output.csv 见 `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/ascii_output.r:L54-L55` |
| thermo 热容/kappa | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/thermo.r:L63-L96` | Cc（单元热容，逐材料质量加权）、Cn（节点，accumulate mc/4）、energy、kappa |

### 2.2 核心代码片段

```r94
# MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L436-L446
    a     = ncap;
    b     = -alpha * ddepo * dt / (gamma * te^(gamma - 1));
    c     = a * te + q + b * te^gamma + beta * ge;
    tenew = R26_SSI(a, b, c, gamma, err=1e-6);

$-------------------------------------------------
$   find problematic nodes and correct temperature
$-------------------------------------------------

    ind   = pos(tenew < te * param.ssi_trunc);
    tenew[ind] = param.ssi_trunc * te[ind];
```

## 3. 要点速查

SSI 方程（手册 §5.7.1）：$C_n(T'-T) = q + \beta g + \alpha\,\frac{\partial q}{\partial T}\Delta t\,
\frac{T'^\gamma - T^\gamma}{\gamma T^{\gamma-1}}$，其中 $q$ 是本步显式能量（ube 摊到节点 + 辐射与热传导
的 depo·dt），$g$ 为节点鬼能量。整理后 $a=C_n$、$b=-\alpha\,\mathrm{d}q\,\Delta t/(\gamma T^{\gamma-1})$、
$c=aT + q + bT^\gamma + \beta g$。

- 热导率单位 erg/s/cm/eV（温度以 eV 计入）；$\kappa = 3.16\frac{Z+0.2528}{1+0.2528Z}\frac{n k^2 T}{m_e\nu}$，
  $\nu=\frac{4\sqrt{2\pi}}{3}\frac{Zn e^4}{\sqrt{m_e}(kT)^{3/2}}\ln\Lambda$，$\ln\Lambda\ge1$（公式源 tex:L247-L270）。
- 常数：$m_e=9.1096\times10^{-28}$ g、$e=4.8033\times10^{-10}$ statC、$k=1.6022\times10^{-12}$ erg/eV（MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L355-L356）。
- 鬼能量更新：`ge += q - ncap*(tenew - te)`；问题节点 ge 清零后按 `(ge3+ge2)/ge3` 分摊给 ge>0 的节点
  （MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L452-L463）。返回时 ge 除以节点质量还原为比能量（MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L478）。
- 单元内能 `ei += CK_node_to_mcell(4, cn, tenew-te)*Cc`（MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L469-L470）。

## 4. 典型用法

- 读 ssi_pnodes/ssi_penerg（手册 §5.7.2）：pnodes 持续很大 → 步长相对物理太长或网格太粗；
  penerg 绝对值不应随时间持续增长。本机 1G 运行第 1 ns 内从 5302 降到约百，属正常。
- 调参：flf 是"可调 ad hoc 参数"（parameters.r 注释 L90-L93），减小更接近经典热流、增大更扩散；
  dtghost 是含鬼能量占比的步长判据（见 nextdt.r），不在本文件范围。
- 想换热传导模型：改 compute() 里对 thermo.kappa 的处理（L373 的压低规则），不动 heat-1.0 库。

## 5. 与其他部分的耦合

| 方向 | 关联部分 | 关系 |
|---|---|---|
| 上游 | thermo | 提供 kappa/ne/Cc/Cn/te_cell（MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/thermo.r:L95-L96 调 r24_heat_kappa_001） |
| 平行 | radia.md | depo/ddepo 与 heat 的相加后统一进 SSI（MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L86-L96） |
| 下游 | nextdt / ascii_output | ssi_pnodes/ssi_penerg、enghost 是步长与诊断的输入 |

## 6. 常见错误

| 错误信息 | 原因 | 修复 |
|---|---|---|
| `nan values in q and/or dq` | ddepo 含 NaN（辐射或热传导环节） | 先查上一步 radia 日志与材料表范围 |
| 温度单步暴涨被 stepcheck 拦下 | depo·dt 过大或 Cn 过小 | 减小 dtmax；检查 EOS 表低温端 |
| ssi_penerg 持续增长 | 截断频繁、鬼能量堆积 | 减小步长或放宽 ssi_trunc 前先做物理评估 |

## 7. 已知陷阱 / 与文档的差异

- N/A（本文件事实均与源码/手册一致；鬼能量相关陷阱在 pitfalls.md 汇总表）

## 8. 延伸阅读

- 手册 `MULTI-3D_manual_zh.pdf §5.7`（SSI 推导与读数）、`§7.5`（热导率与限流公式）
- `radia.md`（ddepo 的来源）、`overview.md`（SSI 在 compute 中的位置）

## 9. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（逐行对照 compute.r/heat.r/R26_SSI.r/r24_plasma_001 核实） | claude |
