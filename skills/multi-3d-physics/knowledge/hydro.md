---
title: 拉格朗日流体：hydro() 子循环、r24_hydro_001 格式与对称面边界
skill: multi-3d-physics
category: internals
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L498-L588
  - MULTI-3D.2026.2/r94/26_corekit/r24_hydro_001.r:L14-L35
  - MULTI-3D.2026.2/r94/26_corekit/r24code/r24_hydro_001.tex:L577-L731
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/new_hydro.r:L44-L68
  - MULTI-3D_manual_zh.pdf §5.5
doc_ref: "MULTI-3D_manual_zh.pdf §5.5, §15.2"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 流体力学
  - 拉格朗日
  - 子循环
  - 人工粘性
  - 边界条件
---

# 拉格朗日流体：hydro() 子循环、r24_hydro_001 格式与对称面边界

> **TL;DR**：显式交错网格拉氏解算器，一个大步分 64 个子循环（CFL）；r24_hydro_001 由 r24"文档即代码"
> 生成：半步推进、等熵压力修正、von Neumann–Richtmyer + Landshoff 粘性、压力功分两半、面对节点施冲量。
> 流体约占总 CPU 15%。

## 1. 原理 / 设计动机

辐射/热传导是隐式的，但流体显式且受 CFL 限制，所以 `hydro()` 把 $\Delta t$ 分成 `hcycles`=64 个子步
（手册 §5.5.1）。子步之间只做最简单的**等熵压力估计** $P = P_0 + c^2(\rho-\rho_0)$，声速平方 $c^2$ 与
粘性系数在整个大步内不变，温度不在子循环中更新。核心解算器 `r24_hydro_001` 不是手写 C，而是由
LaTeX 里的可执行公式（r24 语言）翻译而来——想知道格式，直接读推导文档
`MULTI-3D.2026.2/r94/26_corekit/r24code/r24_hydro_001.tex`（手册 §15.2 notebox 同此说明）。

推导要点（tex:L46-L78）：交错网格上 $\mathbf{r}_i$、$\mathbf{v}_i$、$m_i$ 在节点，内能 $E_j$ 在单元；
对离散拉格朗日量取变分得节点运动方程 $m_i\ddot{\mathbf{r}}_i=\sum_k (P_{c_{k,0}}-P_{c_{k,1}})\,
\partial V^{face}_k/\partial \mathbf{r}_i$，即每个三角形界面对其 3 个节点施加压力冲量。

## 2. 源码实际实现 / 权威定义

### 2.1 关键位置

| 功能 | 锚点 | 说明 |
|---|---|---|
| hydro() 主体 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L498-L588` | 建 specs.hydro → 取数 → 子循环 → 打包 work/r/v |
| r24_hydro_001 调用 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L552-L553` | 首单元补零（p、c2a、mcext 从 0 号开始），dtsub = dt/64 |
| 子循环循环体 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L546-L577` | 累计压力功 worksum -= work；末子步后 break |
| 负体积提前退出 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L566-L568` | vol≤0 或 r 含 NaN 即跳出，交给 hydrocheck 报错 |
| 子步间压力估计 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L575` | `pnew = press + c2*(rhonew - rhoold)` 等熵修正 |
| r24_hydro_001 接口 | `MULTI-3D.2026.2/r94/26_corekit/r24_hydro_001.r:L14-L35` | 18 个参数的官方文档（含 bi/bv/bl/bp） |
| 格式推导（半步/面积/压力/功/动量/位置） | `MULTI-3D.2026.2/r94/26_corekit/r24code/r24_hydro_001.tex:L577-L731` | 六个步骤的逐条公式（见 §3） |
| 边界数据生成 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/new_hydro.r:L44-L68` | sethydro：fw 权重（三角形 1）、fn/fc、bv/bi/bl/bp；gridid 变化才重建 |
| 边界分类 | `MULTI-3D.2026.2/r94/26_corekit/m3d_hydro_boundary_001.r:L2-L14` | bi（0 起）、bv（法向/棱向）、bl（=0 表示受棱约束）、bp（=0 表示受面约束） |
| ca/cb/hcycles | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L27-L34` | hcycles=64、ca=2（非线性）、cb=0.1（线性） |
| press/c2 来源 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/thermo.r:L63-L88` | 逐材料质量加权；c2 用 `MULTI-3D.2026.2/r94/26_corekit/get_p_and_e.r:L1-L10` 的 sound_speed |
| hydrocheck | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L145-L204` | NaN 位置 / 负体积（列前 10 个单元）→ code=2 |

### 2.2 核心代码片段

```r94
# MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L552-L569
       r24_hydro_001(r, v, mn, p, c2a, mcext, ca, cb, fw, fn, fc, dtsub,
       bi, bv, bl, bp, work);

$-------------------------------------------------
$   accumulate mechanical work
$-------------------------------------------------

       worksum     = worksum - work;
       if(i == nsub)break;

$-------------------------------------------------
$   compute new volume and density
$-------------------------------------------------

       vol      = CK_vol(cn, r);
       if(min(vol) <= 0) break;
       if(sum(algorithm_IEEE_nan(r)) > 0)break;
       rhonew   = mc / vol;
```

## 3. 要点速查

一个子步 δt 做六件事（公式全部出自推导文档，与生成的 C 逐行对应）：

1. 位置半步推进 $\mathbf{r}\leftarrow\mathbf{r}+\mathbf{v}\,\delta t/2$
   （`MULTI-3D.2026.2/r94/26_corekit/r24code/r24_hydro_001.tex:L577-L583`）；
2. 逐三角形面算矢量面积 $\mathbf{A}$、面体积 $V^{face}=\mathbf{A}\cdot\mathbf{r}_0/3$、面体积变化率
   $\dot V^{face}=\mathbf{A}\cdot(\mathbf{v}_0+\mathbf{v}_1+\mathbf{v}_2)/3$、单元特征长度
   $\ell = g\,V/A_{\max}$（四面体 $g=3$；`MULTI-3D.2026.2/r94/26_corekit/r24code/r24_hydro_001.tex:L689-L705`）；
3. 有效压力：等熵修正 $P\leftarrow P - c^2 M\dot V\,\delta t/(2V^2)$
   （`MULTI-3D.2026.2/r94/26_corekit/r24code/r24_hydro_001.tex:L707-L722`）+ 压缩时
   ($\dot\ell<0$)人工粘性 $Q=\frac{M}{V}\dot\ell\,(C_a\dot\ell - C_b\sqrt{|c^2|})$
   （`MULTI-3D.2026.2/r94/26_corekit/r24code/r24_hydro_001.tex:L724-L731`）；
4. 压力功分两半：速度更新前后各累 $\tfrac12 P\dot V\,\delta t$，保证动能精确守恒
   （`MULTI-3D.2026.2/r94/26_corekit/r24code/r24_hydro_001.tex:L733-L741`、
   `MULTI-3D.2026.2/r94/26_corekit/r24code/r24_hydro_001.tex:L775-L801`）；
5. 动量：$\mathbf{v}_{n_{j,i}} \mathrel{+}= (P_{c_{j,0}}-P_{c_{j,1}})\mathbf{A}_j\,\delta t/(3m_{n_{j,i}})$
   （`MULTI-3D.2026.2/r94/26_corekit/r24code/r24_hydro_001.tex:L743-L755`）；
6. 边界条件 + 位置第二个半步（`MULTI-3D.2026.2/r94/26_corekit/r24code/r24_hydro_001.tex:L757-L809`）。

边界三类节点（手册 §5.5.2）：恰在一个对称面上 → `bl=1、bp=0`，速度投影到面内（滑移）；两面对称面交线上 →
`bl=0、bp=1`，只能沿棱运动；角点（三个及以上对称面）→ 两者皆 0，固定。统一实现为
$\mathbf{v} = b_\perp\mathbf{v}^* + (b_\parallel - b_\perp)(\mathbf{b}\cdot\mathbf{v}^*)\mathbf{b}$
（`MULTI-3D.2026.2/r94/26_corekit/r24code/r24_hydro_001.tex:L325-L368`、
`MULTI-3D.2026.2/r94/26_corekit/r24code/r24_hydro_001.tex:L757-L767`）。

单位：press dyn/cm2、c2 的平方根 cm/s、work erg；r24_hydro_001 修改传入的 r/v/P，W 返回压力功。

## 4. 典型用法

- 判读子循环失败：日志 `CRASH BY` + `N cells with negative volume` 来自 hydrocheck，
  引擎自动缩步长重试（见 pitfalls.md 表）。
- 调粘性：ca 过小激波振荡、过大过热；cb 通常 0.1 不动。
- 改子循环数：hcycles 影响机时（流体占 15%）与稳定性；内爆后期失败频繁可增大。
- 想验证能量守恒：比较 enint+enkin 增量与（激光+辐射+热传导沉积+压力功）的积分。

## 5. 与其他部分的耦合

| 方向 | 关联部分 | 关系 |
|---|---|---|
| 上游 | thermo | press/c2/rho/mn/mc（质量加权）；project/ALE 后由 gridid 触发重建 specs.hydro |
| 库函数 | `MULTI-3D.2026.2/r94/26_corekit/r24_hydro_001.r:L14-L35` | 由 26_r24 从 tex 生成，勿手改 .c |
| 下游 | compute() | work 进 ube；r/v 写回 state 后过 hydrocheck |

## 6. 常见错误

| 错误信息 | 原因 | 修复 |
|---|---|---|
| `N cells with negative volume` | 大变形/激波拍打界面，子步内体积翻负 | 自动重试；频繁则加密网格或提前 ALE 窗口 |
| 动能异常大 | 粘性系数被改错（ca 过小） | 恢复 ca=2、cb=0.1 |
| 边界穿透 | specs.hydro 未随新网格重建 | 不要绕过 hydro_set 的 gridid 机制 |

## 7. 已知陷阱 / 与文档的差异

- N/A（r24 tex 即权威推导；"文档没说的"如粘性具体适用范围不在此展开）

## 8. 延伸阅读

- 手册 `MULTI-3D_manual_zh.pdf §5.5`（子循环与边界）、`§15.2`（接口表）
- `overview.md`（hydro 在 compute 中的位置与检查）、`heat_ssi.md`（压力功进入 ube 之后的去向）

## 9. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（逐行对照 compute.r/new_hydro.r/r24_hydro_001.r+tex 核实） | claude |
