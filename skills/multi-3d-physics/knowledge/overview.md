---
title: MULTI-3D 一个时间步：compute() 的流程与四道检查
skill: multi-3d-physics
category: overview
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L40-L133
  - MULTI-3D.2026.2/r94/25_dt_engine/STEP2025.r:L127
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/INFO.summary:L4-L11
  - MULTI-3D_manual_zh.pdf §5.2
doc_ref: "MULTI-3D_manual_zh.pdf §5"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 时间步
  - compute
  - 检查函数
  - 能量诊断
  - CPU占比
---

# MULTI-3D 一个时间步：compute() 的流程与四道检查

> **TL;DR**：引擎每段调用一次 `compute(specs, state, thermo, dt)`，内部按 激光 → 流体 → 辐射 → 热传导 → SSI 五段推进，
> 每段后有检查函数把关；任何检查不过返回 `res.code = 2`，引擎回退重试。辐射占机时约 70%。

## 1. 原理 / 设计动机

3D 引擎（`STEP2025`）只负责调度：段首算 thermo、段中调 `compute`、段末输出与 `nextdt`
（手册 `MULTI-3D_manual_zh.pdf §5.1`）。全部物理集中在一个用户可改写的 `compute()` 里，
顺序固定、失败即整体作废（原子步），这样能量收支严格守恒：激光沉积、压力功都先进"待沉积能量"
`ube`，最后由 SSI 一次性换成节点温度（手册 §5.3）。四道检查函数（hydrocheck/radiacheck/ssicheck/stepcheck）
把"数值上已坏"的步挡在时间推进之前，交给引擎缩小步长重试。

## 2. 源码实际实现 / 权威定义

### 2.1 关键位置

| 功能 | 锚点 | 说明 |
|---|---|---|
| 待沉积能量 ube | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L40-L41` | `ube = state.ei - thermo.energy`，随后 `state.ei` 重置为温度相容值 |
| 激光段 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L47-L51` | `laser()` 返回 depo（功率），`ube += depo*dt` |
| 流体段 + hydrocheck | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L57-L63` | `ube += res_hydro.work`；负体积/NaN 即返回 code=2 |
| 辐射段 + radiacheck | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L69-L73` | `new_radia()` 返回 `*`（失败）时 radiacheck 拦下 |
| 热传导段 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L79-L80` | 返回节点 depo/ddepo，不单独检查 |
| SSI 段 + ssicheck | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L86-L96` | 单元能量摊到节点（各 1/4），加辐射/热传导项，解温度 |
| 时间推进与终止判定 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L104-L110` | 超过 `max(param.times)` → code=0，info "terminated" |
| stepcheck | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L116-L117` | 对整步结果做最后把关 |
| 打包返回 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L123-L133` | code/info/state + nrays/laserin/laserabs/radpow/ssi_pnodes/ssi_penerg |
| 引擎调用点 | `MULTI-3D.2026.2/r94/25_dt_engine/STEP2025.r:L127` | `res = exec(specs.ctrl.compute, [specs, state, thermo1, dt]);` |
| thermo 质量加权混合 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/thermo.r:L38-L96` | 逐材料乘质量求和再除总质量；节点热容 `mn = accumulate(cn, mc/4)` |
| 三个能量诊断量 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/ascii_output.r:L34-L36` | enint/enkin/enghost 定义 |
| 分项 CPU | `MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/INFO.summary:L4-L11` | radia 70.05%、hydro 15.00%、laser 12.03%、ale 1.83% |

### 2.2 核心代码片段

```r94
# MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L40-L51
    ube         = state.ei - thermo.energy;
    state.ei    = thermo.energy;

$-------------------------------------------------
$   laser deposition
$-------------------------------------------------

    cpu(<laser>);
    res_laser   = laser(specs, state, thermo, dt);
    state.int   = res_laser.int;
    state.depo  = res_laser.depo;
    ube         = ube + res_laser.depo * dt;
```

## 3. 要点速查

`res.code` 语义（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L2-L13` 头注释）：**0** = 成功且已过结束时刻（info 含 "terminated"）；
**1** = 成功；**2** = 本步失败（info 为原因列表）。

四个检查函数（手册 §5.8 有对照表）：

| 函数 | 锚点 | 查什么 | 日志原文 |
|---|---|---|---|
| hydrocheck | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L145-L204` | 位置 NaN；任一单元体积 ≤ 0（最多列 10 个单元号/质心/质量） | `nan in state.r`；`%g cells with negative volume` |
| radiacheck | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L217-L231` | `new_radia` 返回 `*`（连续 4 个方向求解失败） | `radiation transport failed` |
| ssicheck | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L244-L260` | q 或 dq 含 NaN | `nan values in q and/or dq` |
| stepcheck | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L275-L322` | 全部状态量 NaN；单步温度变化 ≥ deltaT（1e4 eV） | `nan in state variable`；`excesive temperature change` |

失败时 `ascii_output` 先打 `CRASH BY` 再逐行打 `rem = ...`（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/ascii_output.r:L21-L28`）。

CPU 占比（本机 1G 算例 1592 s 实测，`MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/INFO.summary:L4-L11`）：radia 70.05 / hydro 15.00 /
laser 12.03 / ale 1.83 / heat 0.12 / ssi 0.08 / rest 0.91（%）。

与 2D 的一句话对照：2D 把弛豫→聚变→流体→HIB→射线→输运全塞进 `M20_Step` 一个函数、步长判据内藏，
3D 则拆成 `compute` 五段 + 显式检查函数（手册 §14）。

## 4. 典型用法

- 判断某步为何失败：在 `output` 里搜 `CRASH BY`，其后每个 `rem =` 行对应 `res.info` 一条。
- 监控能量守恒：`output.csv` 的 enint+enkin+enghost 应随 laserabs 的积分缓慢趋平；
  enghost 持续增长说明步长偏大（手册 §5.9）。
- `compute` 返回的诊断量可直接在自定义 `STEP`/回调里取用：`res.nrays/laserin/laserabs/radpow/ssi_pnodes/ssi_penerg`。

## 5. 与其他部分的耦合

| 方向 | 关联部分 | 关系 |
|---|---|---|
| 上游 | `MULTI-3D.2026.2/r94/25_dt_engine/STEP2025.r:L127` | 引擎唯一的物理入口，thermo 在段首已备好 |
| 下游 | ascii_output / binary_output / nextdt | 消费 res.code/res.state 与诊断量；失败步仍打印但不写二进制 |
| 内部 | laser/hydro/heat/radia/ssi | 各自的 knowledge 文件见本目录 |

## 6. 常见错误

| 错误信息 | 原因 | 修复 |
|---|---|---|
| `CRASH BY` + `N cells with negative volume` | 网格被内爆严重扭曲 | 非致命，引擎自动缩步长重试；反复出现再加密网格/调 ALE 窗口 |
| `radiation transport failed` | 辐射方向连续 4 次求解失败 | 查最近改动的材料表/群数；见 pitfalls |
| `excesive temperature change` | 单步温度跳变 ≥ deltaT=10000 eV | 缩小 dtmax 或 dtinit |

## 7. 已知陷阱 / 与文档的差异

- `m3d-crash-by-negative-volume-retry.md`：CRASH BY 不是程序崩溃。
- `m3d-ngflag-odd-even-group-split.md`：ngflag=1 时相邻步结果带奇偶差异。

## 8. 延伸阅读

- `laser.md`、`hydro.md`、`radia.md`、`heat_ssi.md`（各物理段）
- 手册 `MULTI-3D_manual_zh.pdf §5`（本章逐段讲解）、§9（引擎与重试）

## 9. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（逐行对照 compute.r/STEP2025.r/INFO.summary 核实） | claude |
