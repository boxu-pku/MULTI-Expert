---
title: MULTI-3D 一次运行的输出文件一览与判读入口
skill: multi-3d-postproc
category: overview
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L12-L98
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/ascii_output.r:L15-L99
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/cpu.r:L1-L29
  - MULTI-3D.2026.2/r94/25_dt_engine/STEP2025.r:L155-L163
  - MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L184-L193
  - MULTI-3D_manual_zh.pdf §12.1
doc_ref: "MULTI-3D_manual_zh.pdf §12.1（输出文件一览）、§11.2（监控运行）"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 输出文件
  - output.csv
  - B文件
  - RESTART
  - 判读
---

# MULTI-3D 一次运行的输出文件一览

> **TL;DR**：3D 运行的主日志是 output/output.csv；三维场只在跨过 `param.times` 请求时刻时写
> r94A 格式的 B\<时间\>；RESTART 链用于续算；名为 \<时间\>/\<时间\>.d 的文件只是给 2D 工具的
> 占位空壳，真实数据都在 B\<时间\> 里。

## 1. 原理 / 设计动机

引擎按"段（segment）"推进，每段含若干时间步。每完成一步就做一次 ASCII 诊断
（output + output.csv 各追加一行）；只有当本步跨过了用户请求时刻 `specs.param.times`
中的一个时刻时，才把两端状态线性插值后写成 r94A 二进制 `B<时间>`；每段结束把末状态
原子写入 RESTART 链，供停止后续算。此外为兼容 MULTI-2D 的后处理工具，每个 B 时刻
还生成一对 MF01/MF02 占位文件。

## 2. 源码实际实现 / 权威定义

### 2.1 关键位置

| 功能 | 锚点 | 说明 |
|---|---|---|
| 每步 ASCII 诊断 + 条件二进制输出 | `MULTI-3D.2026.2/r94/25_dt_engine/STEP2025.r:L155-L163` | mode==1 且 res.code!=2 才调 binary_output |
| 请求时刻筛选与线性插值 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L18-L22` | `times[pos(times>=time1 & times<time2)]`，空则返回 |
| output.csv 的 14 列 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/ascii_output.r:L42-L56` | 列定义唯一权威处 |
| 2D 兼容空壳目录 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L85-L96` | m2d_write 写的是 0，不是场数据 |
| RESTART 链原子写入 | `MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L184-L193` | 先写 k_temporal 再 cp 成 RESTART<n> |
| CPU 分项汇总 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/cpu.r:L1-L29` | User.r 末尾调用，写 INFO.summary |
| GUI 运行时 stdout/stderr | `MULTI-3D.2026.2/r94/CaseManager-1.1/run_case.r:L54-L55` | `RUN>klog 2>klog2` |

### 2.2 核心代码/格式片段

输出节奏（每步 ASCII；只有 mode==1 的正常步才尝试二进制输出）：

```
# MULTI-3D.2026.2/r94/25_dt_engine/STEP2025.r:L155-L163
    exec(specs.ctrl.ascii_output,
         [specs, res, mode, state1, thermo1, state2, thermo2]);
    if(mode == 1)
    {
        if(res.code != 2)
        {
            exec(specs.ctrl.binary_output,
                 [specs, res, state1, thermo1, state2, thermo2]);
        }
    }
```

## 3. 要点速查：输出文件一览表

（以本机完整运行过的 `cases/M3D_spherical_1G_25k` 为实据，470 步、10.16 ns、101 个 B 文件）

| 文件 | 格式 | 产生者 | 内容 |
|---|---|---|---|
| `output` | ASCII | ascii_output.r 每步 | 主日志：网格/材料表加载摘要、每步诊断量、CRASH BY 重试记录 |
| `output.csv` | ASCII 分号分隔 | ascii_output.r 每步 | 14 列诊断量（下表）；**重试步会重复出现同一 step 号** |
| `B<时间>` | r94A 二进制 | binary_output.r | 该时刻三维场（r/T/Tr/depo/rho/zeff/int/f1..f8），插值到请求时刻 |
| `static_cn1/2` | r94A | binary_output.r 首次写 B 时 | 两套网格的四面体连接关系（int32，4×单元数） |
| `<时间>` | MF02 | binary_output.r | 兼容 2D 的"空壳"：4 字节 MF02 + 12 个 float32 占位零（实测 52 字节） |
| `<时间>.d` | MF01 | binary_output.r | 变量目录（名字/位置/长度），让 2D 工具识别本算例 |
| `solid3dA/B` | r94A | 初始网格生成 | 两套网格：连接关系、坐标、cell.id 区域号、ALE 分层（layersF/layersA）等 |
| `RESTART<n>` | r94A | MULTI2025.r 每段末 | 完整状态（step/time/dt/ntry/cn/r/v/mat/mass/te/tr/ge/ei/depo/int/gridid） |
| `k_temporal` | r94A | MULTI2025.r | RESTART 的原子写入中转文件 |
| `INFO.summary` | ASCII | cpu.r（User.r 结束时） | radia/hydro/heat/laser/ssi/ale 分项 CPU 秒与百分比 |
| `cputime` | ASCII | RUN 脚本的 time | `/usr/bin/time` 报告（用户/系统/elapsed/内存峰值） |
| `klog`、`klog2` | ASCII | GUI 运行 | 经 Manager 运行时 `RUN>klog 2>klog2` 的 stdout/stderr（编译信息等） |

output.csv 的 14 列（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/ascii_output.r:L42-L56`，
单位见手册 §12.1 表）：`step, time(s), dt(s), mode, enint(erg), enkin(erg), enghost(erg),
nrays, laserin(erg/s), laserabs(erg/s), radpow(erg/s), ssi_pnodes, ssi_penerg(erg), hash`。
mode=1 正常步；mode=2 为参考步（只做 ASCII 不写 B）。hash 可核对两次运行是否逐位相同。

## 4. 典型用法：三条看结果的路线

1. **GUI**：Manager2015 → Launch → mpp26_22 + Multi2D_times_and_variables（Table），
   配合 rgl4view 三维显示。详见 `gui_workflow.md`。
2. **26_M3DPPS 工具**：scanoutput 画 output.csv 曲线；core_evolution / generate_2d_case /
   get_external_RT 等。详见 `gui_workflow.md` §5。
3. **Python（无 GUI）**：用
   `$MULTI_ROOT/.claude/skills/multi-3d-postproc/tools/r94io.py`
   直接读 r94A 文件；示例脚本
   `$MULTI_ROOT/.claude/skills/multi-3d-postproc/tools/make_figs.py`。
   详见 `python_recipes.md`。

监控运行中的算例：`tail -f output`、`tail -3 output.csv`；健康度看 enghost 是否远小于
enint、dt 是否持续缩小、CRASH BY 是否反复出现（手册 §11.2）。

## 5. 与其他部分的耦合

| 方向 | 关联部分 | 关系 |
|---|---|---|
| 上游 | 25_dt_engine（STEP2025/MULTI2025） | 决定何时调 ascii/binary_output、何时写 RESTART |
| 下游 | mpp26_22/rgl4view | 消费 B\<时间\> + static_cn* 渲染 |
| 下游 | 26_M3DPPS | 消费 output.csv 与 B\<时间\> |
| 下游 | 本 skill 的 r94io.py/make_figs.py | Python 侧读取入口 |
| 兼容 | MULTI-2D 工具（mpp22/Table） | 只认 \<时间\>+\<时间\>.d 目录，3D 下仅为占位 |

## 6. 常见错误

| 错误信息 | 原因 | 修复 |
|---|---|---|
| 找不到某个时刻的 B 文件 | 该时刻不在 `param.times` 里 | 检查输入卡的 times 列表后重跑/续算 |
| 2D 工具读 \<时间\> 全是零 | 3D 不往 MF02 写真实数据 | 改用 B\<时间\>（GUI 或 Python） |
| output.csv 同一步号多行 | 重试：失败步也记一行 | 每个步号取最后一条，见 `python_recipes.md` |

## 7. 已知陷阱 / 与文档的差异

- 与 MULTI-2D 的关键差异：2D 的 \<t\> 文件是真实场数据，3D 的 \<时间\> 只是占位空壳
  （MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L85-L96 写 0）。
- 续算后 output.csv 不会追加新表头（MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/ascii_output.r:L89-L91 表头只在 time==0 写）。
- 更多条目见 `pitfalls.md` 与 agent/pitfalls/ 下 m3d-*.md 系列文件。

## 8. 延伸阅读

- 相关条目：`data_formats.md`（r94A 字节级格式）、`gui_workflow.md`、`python_recipes.md`
- 手册：MULTI-3D_manual_zh.pdf §12.1（文件表）、§11.2（监控）、§11.3（停止与重启/续算）

## 9. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（对照源码与 M3D_spherical_1G_25k 实际产物核对） | claude |
