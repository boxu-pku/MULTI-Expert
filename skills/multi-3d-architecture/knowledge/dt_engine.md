---
title: 时间步进引擎 25_dt_engine：段积分、重试与状态链续算
skill: multi-3d-architecture
category: internals
source_anchors:
  - MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L113-L141
  - MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L143-L215
  - MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L217-L283
  - MULTI-3D.2026.2/r94/25_dt_engine/STEP2025.r:L69-L172
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/nextdt.r:L14-L73
doc_ref: "MULTI-3D_manual_zh.pdf §9"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 引擎
  - 时间步进
  - 续算
  - RESTART
---

# 时间步进引擎 25_dt_engine

> **TL;DR**：MULTI2025 把时间推进做成"段积分 + 状态链"：每段 10 步，成功把新状态压入 RESTART 链，
> 失败把步长乘 √0.5 从段首重来，同一状态失败 4 次判定"有病"回退到上一健康状态；有 RESTART 文件就自动续算。

## 1. 原理 / 设计动机

2D 的时间循环写在算例 User.r 里，崩溃即前功尽弃。3D 把循环抽成对物理无感知的引擎：只要"状态"能序列化
（sgraba/scarga），就能在磁盘上维护一列 RESTART 文件，实现断点续算与回退。概念（state/state-chain/
segment/health）的权威定义在 `MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L9-L36`，手册 §9.1 有中文展开。

## 2. 源码实际实现 / 权威定义

### 2.1 关键位置

| 功能 | 锚点 | 说明 |
|---|---|---|
| 主循环 | `MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L113-L141` | code=1 push、code=2 计数/回退、code=0 退出 |
| get_state | `MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L143-L168` | 有 RESTART 就续算；链空调 newstate（remove_state L170-L178：链长 >1 才删末尾） |
| push_state | `MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L180-L198` | 经 k_temporal 原子写；只留 nrestart 个（update_state L200-L207 回写 ntry） |
| get_restart_files | `MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L209-L215` | `ls RESTART* 2>/dev/null \| sort -V` |
| segment | `MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L217-L270` | dt·dtfactor^ntry、twice、nextdt、project |
| steps | `MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L272-L283` | 段首置 segflag=1 |
| 标准步 | `MULTI-3D.2026.2/r94/25_dt_engine/STEP2025.r:L69-L172` | 见 §2.3 |

### 2.2 主循环与段积分

```r94
# MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L119-L137
        res = segment(specs,state);      $ integrate a segment

        if (res.code == 0) {             $ the simulation finished
            break; 
        }

        if (res.code == 1) {             $ the simulation succeeded
            state = res.state;           $ substitute state
            push_state(specs,state);     $ push state into state-chain
        }

        if (res.code == 2) {             $ the simulation failed

            if (state.ntry >= specs.ctrl.ntrymax) { $ ill state
                remove_state(specs);                $ remove state from chain
                state = get_state(specs);           $ get a health state
            }

            state.ntry = state.ntry + 1;            $ set state.ntry in memory
            update_state(specs,state);              $ and in disk
```
segment 要点（L217-L270）：`dt = state.dt*(dtfactor)^(ntry)`（L219）；twice=1 时先用 2·dt 走 n/2 步
做参考解 mode=2（L231-L238）；段末调 nextdt（L248），`dt<=0` 判该段失败（L250-L253）；compute 报
code=0 则整段报完成（L255-L258）；成功则 project 段末重映（L260-L263）、`ntry=0`、记录新 dt（L265-L268）。

### 2.3 STEP2025：一步的标准流程

段首（segflag==1）重算 thermo1（L105-L112），否则复用 specs.thermo；每步调 compute（L127）；
ascii_output 每步必调、包括失败的步（L155-L156）；binary_output 仅 `mode==1` 且本步未失败时调
（L157-L163）；成功则把 thermo2 存进 specs 供下步复用（L172-L175）。

### 2.4 nextdt：步长的两条判据

```r94
# MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/nextdt.r:L26-L28
    time  = state1.time;
    dtmax = specs.param.dtmax;
    dtA   = algorithm_interpola_lin1d(dtmax#1, dtmax#2,time,1e18);
```
- 判据 A（dtA）：查"时间-最大步长"表，越界返回 1e18。出厂 dtmax 表两个时间点都是 0（见 pitfalls），
  实际不限步长。
- 判据 B（dtB）：鬼能量占比 `factor = |Σ m·ge| / (Σei + Σkin)`（L42）超过 `dtghost`（0.04）→ dtB=-1
  整段作废（L48-L49）；否则 `dtB = dtin / max(sqrt(factor/dtghost), 1/dtfactor)`（L50-L55），
  即占比维持在阈值附近且每段最多放大 1.5 倍。
- `dt = min(dtA:dtB)`（L61），≤0 由引擎判段失败。

### 2.5 真实重试日志（摘自中文手册 §9.4，M3D_spherical_1G_25k，已删能量行）

```text
   compute() -------------------------------------
      time             = 8.50072e-09          <- 第 354 步，dt = 64.4 ps
      dt               = 6.44046e-11
   ascii_output() --------------------------------
      CRASH BY
      rem              = 4 cells with negative volume
   compute() -------------------------------------
      time             = 8.2431e-09           <- 回到段首
      dt               = 4.5541e-11           <- 64.4 ps * sqrt(0.5) = 45.5 ps
      segflag          = 1
```
该日志是手册作者本机运行的摘录（本仓库算例目录无 output 可比对，**逐字核对待验证**），机制与源码一致。

### 2.6 教学程序与文档

`MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L105-L111` 的文档列出 oscilador.r（Mathieu 振子）与 marshak.r（Marshak 波）；模块目录里
另有 hydro.r/hydro_1D.r（一维 Sod 激波管，`MULTI-3D.2026.2/r94/25_dt_engine/hydro_1D.r:L3-L5` 头注注明由 doc/hydro_1D.tex 经 r24 生成）。
三者都用 `x.2.build <入口名>` 独立构建；文档见 `MULTI-3D.2026.2/r94/25_dt_engine/doc/`（手册 §9.8）。

## 3. 要点速查（调参建议，摘自手册 §9.9）

| 参数 | 出厂值 | 建议 |
|---|---|---|
| nsteps | 10 | 保持；太小则重映过于频繁，太大则一次失败浪费多 |
| dtfactor（ctrl） | √0.5 | 内爆末期失败频繁可设 0.5 |
| ntrymax | 4 | 频繁大回退（步号倒退 >10）可增至 6 |
| nrestart | 4 | 高分辨率状态文件约 30 MB/个，磁盘紧张设 2 |
| twice | 0 | 需严格误差控制才置 1（机时翻倍，nsteps 须偶数） |
| dtghost | 0.04 | 前期 dtB=-1 频繁可放宽 0.06-0.08；turbo 算例设 4 或 1e12 等于关闭判据 B |
| dtmax | 退化表 | 出厂值不生效；要固定步长须自设表（手册 §9.5 给了示例格式） |

## 4. 典型用法

```bash
cd $MULTI3D_ROOT/cases/M3D_spherical_MG_25k
grep -c "CRASH BY" output            # 重试总次数
ls RESTART* | sort -V                # 当前状态链（续算即直接再跑 ./RUN）
```

## 5. 与其他部分的耦合

| 方向 | 关联部分 | 关系 |
|---|---|---|
| 上游 | User.r | 提供 specs.ctrl 与回调名 |
| 每步 | STEP2025→compute（算例） | 物理；code 语义 0/1/2 |
| 每段 | nextdt、project（算例） | 步长与 ALE 重映 |
| 磁盘 | RESTART<n>、k_temporal | 状态链；ktag 是运行标记（RUN 写/删） |

## 6. 常见错误

| 现象 | 原因 | 处理 |
|---|---|---|
| output 出现重复步号 | 失败段回退后同一步号重算 | 取每步号最后一次记录（scanoutput 的 Select valid steps） |
| 同一时刻反复 CRASH BY | 网格/物理死点 | 减 dtmax 或加密网格；见手册 §11 排错表 |
| 结束后再 RUN 又跑一段 | RESTART 链仍在 | 正常：最后一段重算后即退出（手册 §9.7） |

## 7. 已知陷阱 / 与文档的差异

- `agent/pitfalls/m3d-dtmax-table-degenerate.md`（出厂 dtmax 表不生效）。
- `agent/pitfalls/m3d-parameters-duplicate-assignments.md`（dtinit/dtfactor 双写，后者生效——注意 ctrl
  里的 dtfactor=√0.5 在 User.r，parameters.r 里的 dtfactor=1.5 是 nextdt 的放大上限，两者是不同成员）。

## 8. 延伸阅读

- 相关条目：`knowledge/case_anatomy.md`（回调契约）、`knowledge/ale.md`（project 段末动作）
- 手册：§9 全章、§11（监控/重启/排错）

## 9. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建 | claude |
