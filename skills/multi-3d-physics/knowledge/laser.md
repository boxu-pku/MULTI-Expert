---
title: 激光：beam()/rays() 光束定义、ray_2011 追踪与逆韧致吸收
skill: multi-3d-physics
category: internals
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/Laser.r:L94-L187
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/beams_hybrid.r:L11-L119
  - MULTI-3D.2026.2/r94/ray-2.2/ray_2011.r:L60-L84
  - MULTI-3D.2026.2/r94/26_corekit/r24code/r24_plasma_001.tex:L103-L123
  - MULTI-3D_manual_zh.pdf §7.3
doc_ref: "MULTI-3D_manual_zh.pdf §7.1-§7.3"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 激光
  - 射线追踪
  - 逆韧致吸收
  - 临界密度
  - beam
---

# 激光：beam()/rays() 光束定义、ray_2011 追踪与逆韧致吸收

> **TL;DR**：`beams_*.r` 硬编码光束配置，`beam()` 在光斑内布光线起点，`rays()` 按脉冲表取区间平均功率；
> `ray_2011` 把光线当"伪粒子"在折射率场中推进，功率按逆韧致吸收衰减；对称面反射允许只放半束。

## 1. 原理 / 设计动机

光线是"伪粒子"：以无量纲折射率 $n$ 运动（`MULTI-3D.2026.2/r94/ray-2.2/doc/2012_ray_tracing.tex:L24-L75`）：
$$\frac{d^2 \mathbf{r}}{d\xi^2} = \nabla\frac{n^2}{2},\qquad n^2 = 1-\frac{n_e}{n_c},\qquad
n_c = \frac{\pi m_e c^2}{e^2 \lambda^2},$$
$\xi$ 近似光程；单元内 $\nabla n^2$ 取常量，轨迹为抛物线。功率沿程衰减
$dI/d\xi = -(\nu_e/c)(1-n^2)I$，即逆韧致吸收。临界密度与碰撞频率由
`r24_laser_abs_001` 给出（`MULTI-3D.2026.2/r94/26_corekit/r24_plasma_001.r:L14-L24`；公式源
`MULTI-3D.2026.2/r94/26_corekit/r24code/r24_plasma_001.tex:L103-L123`：$n_c$ 取 Atzeni 2004 Eq.(11.30)，
$\nu_i=\frac{4\sqrt{2\pi}}{3}\frac{Z n_i e^4}{\sqrt{m_e}(kT_i)^{3/2}}\max(1,\ln\frac{4kT_i}{\hbar\omega}-\gamma)$
（Meyer-ter-Vehn 2019 Eq.(53)），$\ell = c/\nu_i$，CGS + eV 单位）。
用源码常数（$m_e=9.109610\times10^{-28}$ g、$e=4.8033\times10^{-10}$ statC、$c=2.9979\times10^{10}$ cm/s）
自算 351 nm：$n_c = 9.05\times10^{21}\,\mathrm{cm^{-3}}$。

## 2. 源码实际实现 / 权威定义

### 2.1 关键位置

| 功能 | 锚点 | 说明 |
|---|---|---|
| set_laser | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/Laser.r:L5-L69` | 首次建 ray_data；对称面重排 L19-L23（mm:nx:ny:nz）、调 `ray_2011_data` L29、折射开关 `opt.flag=1` L35、按 `param.master` 选配置 L56-L67 |
| laser() 主体 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/Laser.r:L94-L187` | 算 mfp/ncr → 逐束取 rays → 追踪 → 平滑 → 强度 |
| 准真空限制 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/Laser.r:L117-L119` | `rho < laser_rholim` 的单元温度按不低于 `laser_templim` 算吸收（参数 `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L73-L80`：0.001 g/cm3、10 eV、smooth=1） |
| rays() | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/Laser.r:L204-L261` | 区间平均功率；光线数按 mt/m 表随时间从 0 增到 10000 |
| energy() | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/Laser.r:L275-L285` | 脉冲表功率的梯形积分能量 |
| beam() | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/Laser.r:L321-L438` | 参数文档 L321-L350；方格布点+圆内/shape 裁剪 L359-L392；固定种子随机重排 L415-L420 |
| beams_hybrid | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/beams_hybrid.r:L11-L119` | NIF N221204 脉冲表 L18-L21（ns、TW）；CGS 换算 L27-L28；按 3 MJ 归一 L34-L36；mask L43-L44；入射角 30° L50；公共参数 L56-L63（fwhm 0.05 cm、每束 100 点、瞄准点 (0,0,0.528)）；两个半束 L83-L91；轴向 beamH L101-L103（本算例 mask=1 使其功率为 0）；beams 列表 L109 |
| beams_NIF | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/beams_NIF.r:L11-L135` | 2.05 MJ 归一 L34-L36；unbal/equnbal L49-L50；瞄准点 L62-L65；外锥 50°/44.5° + 内锥 30°/23° 共 5 束 L85-L121 |
| ray_2011 主控 | `MULTI-3D.2026.2/r94/ray-2.2/ray_2011.r:L60-L84` | 文档 L60-L83、函数 L84：入射/逃逸/沉积功率 pwr[1:3] |
| ray_2011_data | `MULTI-3D.2026.2/r94/ray-2.2/ray_2011.r:L1-L32` | 静态拓扑；opt 选项 nmax/flag/delta/nmaxray/debug |
| 对称面反射 | `MULTI-3D.2026.2/r94/ray-2.2/ray_2011.r:L352-L400` | `ray_reflection`：出块光线镜面反射回来 |
| 单射线推进 | `MULTI-3D.2026.2/r94/ray-2.2/ray_trace.r:L1-L76` | 返回码 1-4（nmax 用尽/出格/全吸收/无出口） |

### 2.2 核心代码片段

```r94
# MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/Laser.r:L210-L223
    power = (energy(beam, t2) - energy(beam, t1))/(t2 - t1);
    if(power<=0) return([]);

$-------------------------------------------------
$ compute ray identifiers n     
$-------------------------------------------------

    n1 = ceil( getvalue(beam.mt, beam.m, t1));
    n2 = floor(getvalue(beam.mt, beam.m, t2));
    if(n1 <= 0) n1 = 1; 
    if(n2 < n1) n2 = n1; 
    n       = n1 ... n2;
    num     = #beam.x;
    n       = (n - 1) % num + 1;
```

平滑（MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/Laser.r:L163-L168）：`depoA = factor*depo + (1-factor)*state.depo`（`laser_smooth`=1 时不平均），
保持总沉积功率不变重标定后，强度 `int = depo / vol / (ne/ncr) * mfp` 仅用于输出。

## 3. 要点速查

- `beam()` 参数：`uz/ux` 方向对、`r` 瞄准点、`fwhm` 光斑直径(cm)、`num` 采样点数、`shape` 1 圆/2 半圆/3 1/8 扇形、
  `pt/p` 功率表、`mt/m` 光线数表、`lambda` 波长(cm)；返回每条光线起点 x,y,z、方向 u、权重 w（和为 1）。
- 折射开关 `ray_data.opt.flag`：1 开；0 关时改在临界面按 `opt.delta` 共振吸收（`MULTI-3D.2026.2/r94/ray-2.2/ray_2011.r:L23-L25`）。
- 归一能量：beams_hybrid 3e13 erg（25k/1G/turbo）或 3.5e13（60k/130k/hybrid_130k）；beams_NIF 2.05e13 erg。
  1 MJ = 1e13 erg。
- mask 与轴向束：球形算例 `mask = time < 1`（秒制恒真）覆盖了 5.1 ns 的原设计，
  beamH 功率乘 (1-mask)=0，实际只有两个 30° 半束；hybrid_130k 才启用斜坡 mask 与 beamH。
- 波长 0.000035 cm = 351 nm（三倍频）；温度单位 eV、功率 erg/s。

## 4. 典型用法

- 换驱动能量：改 `beams_*.r` 归一行的目标能量即可，脉冲形状不变。
- 关折射做对比：`ray_data.opt.flag = 0`（MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/Laser.r:L35 处），并按需设 `opt.delta`。
- 读结果：`output.csv` 的 `laserin/laserabs`（对称块内功率）；对称块占整腔 1/48，总入射 = laserin*48。
- 判读日志：`beams_hybrid()` 打的 `energy = ... MJ` 是归一前值（陷阱见 §7）。

## 5. 与其他部分的耦合

| 方向 | 关联部分 | 关系 |
|---|---|---|
| 上游 | thermo | 提供 ne、zeff、te、rho、vol（MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/Laser.r:L109-L119） |
| 核心 | `MULTI-3D.2026.2/r94/ray-2.2/ray_2011.r:L84` | ray_2011(ray_data, rays, r, rhon, mfp)；rhon 为节点 ne/ncr，extnodes 强制 0 |
| 下游 | compute() | depo 进 ube；laserin/laserabs 进 output |

## 6. 常见错误

| 错误信息 | 原因 | 修复 |
|---|---|---|
| `bad value of specs.param.master`（MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/Laser.r:L66） | param.master 不是 hybrid/NIF | 改 parameters.r 的 master |
| 吸收系数异常大/发散 | 低密度区 te 过低 | 属设计内：准真空限制已处理，勿改 laser_templim 除非明白后果 |
| 光线全部逃逸 laserabs≈0 | 密度低于临界面（n_e < n_c 处 mfp 极大） | 检查 laserin 是否为 0（光束没开）或初始等离子体标长 |

## 7. 已知陷阱 / 与文档的差异

- `m3d-beams-energy-log-pre-normalization.md`：日志 energy 是归一前值，物理分析以 output.csv 的 laserin 积分为准
  （手册 §7.2 warnbox 同此结论）。
- 球形算例 beamH 轴向束功率恒 0（mask 被第二行覆盖，`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/beams_hybrid.r:L43-L44`），手册 §7.2 描述的"混合光束"
  行为只属于 `M3D_hybrid_MG_130k` 的 beams_hybrid.r，读时注意区分算例。

## 8. 延伸阅读

- 手册 `MULTI-3D_manual_zh.pdf §7.1-§7.3`、`§5.4`
- `radia.md`（辐射侧）、`../multi-case-runner`（跑算例）

## 9. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（逐行对照 Laser.r/beams_*.r/ray_2011.r/r24_plasma_001 核实；ncr 自算 9.05e21） | claude |
