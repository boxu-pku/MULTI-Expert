---
title: 监控、停止与续算（RESTART 状态链）
skill: multi-3d-case-runner
category: recipes
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/compute.r:L22-L27
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/ascii_output.r:L62-L66
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/nextdt.r:L67-L72
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/compute.r:L109-L109
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/cpu.r:L1-L29
  - MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L143-L168
  - MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L180-L198
  - MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L145-L150
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/User.r:L47-L47
  - MULTI-3D.2026.2/r94/CaseManager-1.1/clear_case.r:L73-L86
  - manual_zh/chapters/ch09_engine.tex §9.7
  - manual_zh/chapters/ch11_running.tex §11.3
doc_ref: "manual_zh/chapters/ch09_engine.tex §9; manual_zh/chapters/ch11_running.tex §11.3"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 监控
  - 续算
  - RESTART
  - ktag
  - 性能
---

# 监控、停止与续算

> **TL;DR**：`tail output` / `tail -1 output.csv` 看进度；健康度看 enghost、dt、ssi_pnodes；
> 停止按 PID 杀（别按名字 pkill）；再跑一次 `./RUN` 即自动从 `RESTART*` 续算；
> 从头开始用 `Manager2015 CLEAR`，不可恢复。

## 1. 看进度与日志块结构

每一步在 `output` 里打印三组块（回调与行号对应 1G_25k 算例内文件）：

- `compute() ---`：步首，打印 time、dt、segflag（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L22-L27`）；
- `ascii_output() ---`：步末，打印 step/time/dt 与能量诊断（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/ascii_output.r:L62-L66`），
  失败的步只打 `CRASH BY` + `rem` 明细；
- `nextdt() ---`：段末，打印 old dt、factor（鬼能量占比）、dtA、dtB、new dt
  （`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/nextdt.r:L67-L72`）；
- `binary output()---`：仅当本步跨过 `times` 的时刻时打印（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L42`）。

看进度命令：

```bash
tail -f $CASE/output          # 跟踪（Ctrl-C 退出 tail，不影响模拟）
tail -1 $CASE/output.csv      # 最后一步：step;time;dt;mode;enint;enkin;enghost;...
```

`output.csv` 列由 `ascii_output.r` 的 list 决定；**重试会让同一步号出现多行**
（失败的段重算一遍），做曲线取每个步号的最后一次。档案：
`agent/pitfalls/m3d-output-csv-duplicated-steps.md`。

## 2. 健康度指标

| 指标 | 健康 | 异常 |
|---|---|---|
| `enghost` vs `enint` | |enghost| 远小于 enint（1G_25k 末步：363 J vs 30.6 kJ） | 同量级 → dtB=-1 反复作废段 |
| `factor`（nextdt 块） | < dtghost（0.04） | 持续贴阈值 → 步长被压小 |
| `dt` | 平稳或有界波动 | 单调缩小到极小 → 有死点 |
| `ssi_pnodes` | 量级稳定 | 持续增长 → SSI 截断频繁 |
| `CRASH BY` | 偶发、不同时刻 | 反复出现在同一时刻 → 网格死点（见 troubleshooting） |

**密集重试不等于要挂**（MG_130k 实测，2026-12-22）：8.3–8.45 ns 与 9.0–9.4 ns 两段几乎每段都重试，
371–380 段试满 5 次、dt 一路降到 4.4 ps 才通过，全程 18 次 CRASH BY；某个状态的 `ntry` 达到 `ntrymax` 时
引擎丢弃它、退回链上更早的 RESTART（`MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L132-L135`），
程序不会因此退出，最终 500 步正常跑完。判断"卡死"看 `output.csv` 的修改时间是否还在更新，不看 CRASH BY 的个数。
另：`CRASH BY` 只计步内硬失败；段末检查不过的整段重算不打印它，所以 csv 里重复的步号远多于 CRASH BY 的个数是正常的。

## 3. 正常结束的标志

依次出现：`rem              = terminated`（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L109`，time 超过 max(times) 时写入）、
`User.r` 的结束时间行（`multi3d()--- end time : ...`）、
`Allocated memory: N-N=0`（内存分配/释放平衡）；随后 `ktag` 被删除、
`cputime` 与 `INFO.summary` 写入。**只有这三样齐了才算正常结束**；
"ktag 消失"也可能是进程被杀（见 §5）。

## 4. INFO.summary 与 cputime

`INFO.summary` 由 cpu 回调在结束时写出：Total CPU 与 radia/hydro/heat/laser/ssi/ale/rest
百分比（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/cpu.r:L1-L29`）。`cputime` 是 `/usr/bin/time` 的 stderr
（user/sys/elapsed/maxresident）。1G_25k 实测（2026-12-21）：
`1386.24user 213.18system 26:44.40elapsed 99%CPU`，Total CPU = 1592.17 s
（radia 70.05%、hydro 15.00%、laser 12.03%、ale 1.83%、heat 0.12%、ssi 0.08%），
约 3.4 s/步，单进程单线程。

`cputime` 每次运行追加两行（计时行 + pagefaults 行），续算后末尾仍是这两行（更早的 `Terminated`
是被杀时留下的旧记录）。`INFO.summary` 的 Total CPU **只统计本次进程**：续算后从头计，不含被中断前那段。
MG_130k 续算段实测（2026-12-22）：`7253.80user 1685.74system 2:29:01elapsed 99%CPU`，Total CPU 8939.07 s
（radia 89.06%、laser 7.06%、hydro 3.13%、ale 0.49%），峰值内存 4.25 GB，约 18 s/步。

## 5. 停止一个正在运行的算例（按 PID，不要按名字）

所有 3D 算例的可执行文件都叫 `multi3d`，进程名不含算例目录名；
`pkill -x multi3d` 会把**所有**正在跑的算例一起杀掉（2026-12-21 实际发生过一次误杀）。
正确做法：先列 PID 与工作目录，只杀目标算例的那一个：

```bash
for p in $(pgrep -x multi3d); do echo "$p $(readlink /proc/$p/cwd)"; done  # PID ↔ 算例目录
kill <属于目标算例目录的 PID>                                              # 只杀这一个
ps -p <PID> 2>/dev/null || true                                            # 核验：无输出即已退出
tail -1 <算例>/output.csv                                                   # 不再变化
```

杀掉后 `sh proceso` 随之退出并删除 ktag；若 ktag 还在，确认无进程后 `rm ktag`。状态链保留最近几段末状态，最多损失不足一段（≤10 步）的机时。
档案：`agent/pitfalls/pkill-pattern-kills-other-case-runs.md`（误杀实录）、`agent/pitfalls/pkill-cannot-kill-multi-by-name.md`（既有）。

## 6. 续算机制（RESTART 状态链）

引擎把"健康状态"存成 `RESTART0、RESTART1、…`，正常推进只保留最新 `nrestart` = 4 个
（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/User.r:L47`）。再跑一次 `./RUN` 或 `Manager2015 RUN` 即自动续算：

- `get_state`（`MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L143-L168`）列出 `RESTART*`：链空才调用 `newstate`
  从头建态（`MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L145-L150`）；链非空读最后一个文件，若 `ntry < ntrymax`
  （健康）就从它继续，否则删掉它退到前一个；
- `push_state`（`MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L180-L198`）先把状态写进 `k_temporal` 再 `cp` 成
  `RESTART<n>`——原子写，任何时刻被杀都不会留下半截状态文件。

**续算证据**：新开的段首 `compute()` 的 time 不是 0、step 接着上次编号；
`output`、`output.csv` 继续追加（csv 没有新表头，列序不变）。

**续算时哪些改动生效**：`RUN` 每次都重跑 `x.2.library`，所以 `parameters.r`、
`beams_*.r` 等会重新编译并生效（可以"中途换参数"，如改小 `aleoff` 再续算）；
但 `newstate` 不再被调用（`MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L145-L150`），网格、材料列表、初始条件
不会变——改动必须与已有状态相容。档案：
`agent/pitfalls/m3d-restart-chain-resume-semantics.md`。

**不要删** `RESTART*`、`k_temporal`、`solid3dA/B`、`static_cn*`——删了状态链就断了、删了网格文件连编译都过不了。

## 7. 从头开始

```bash
cd $MULTI/work && ./Manager2015 CLEAR $MULTI/cases/<算例>   # 按 FILELIST 保留源文件
# 无 Manager 时的等价命令：
cd $MULTI/cases/<算例> && find . -maxdepth 1 -type f \
   ! -name '*.r' ! -name RUN ! -name FILELIST ! -name DEPENDENCES ! -name cmp_r -delete
```

CLEAR 的实现（`MULTI-3D.2026.2/r94/CaseManager-1.1/clear_case.r:L73-L86`）：`tar cf .A \`cut -d" " -f1 FILELIST\`` →
`rm *` → `tar xf .A`，即只保留 FILELIST 列的源文件（FILELIST、DEPENDENCES、RUN、*.r、cmp_r），
其余全部删除。**不可恢复**，做之前确认结果是否需要保留。
Manager 无 CLEAR 脚本可用时（无显示器且不想装 GUI 依赖）用上面的 find 等价命令。
档案：`agent/pitfalls/m3d-case-clear-no-script.md`。

## 8. 被中断算例的现场（M3D_spherical_MG_130k，2026-12-22 查看）

进程于 2026-12-21 被 `pkill -x multi3d` 误杀后的目录状态：

- `ktag` **不存在**（进程被 SIGTERM 终止后，`sh proceso` 正常执行了 `rm ktag`）；
  `cputime` 内容是一行 `Terminated`，没有 `INFO.summary`；
- `RESTART1`–`RESTART4` 共 4 个状态文件（各约 9.3 MB，间隔约 20 min）；
- `output` 1977 行，停在 step 46、t=5.23058e-10（约 0.52 ns，总时长 10 ns）；
  output.csv 里 step 40–46 各出现两遍（段被 dtB=-1 作废后重算）。

它说明两点：(a) 被终止后 ktag 不一定残留，判断是否在跑要以进程为准
（`pgrep -x multi3d` + `/proc/PID/cwd`）；(b) 现在 `./RUN` 会从 `RESTART4`
（段首，step 40、t=4.79133e-10）接上，最多损失不足一段的步子。

## 9. 性能参考表

| 算例 | 步数 | 墙钟 | 每步 | 来源 |
|---|---|---|---|---|
| M3D_spherical_1G_25k（灰体 24178 单元） | 470 | 26 min 44 s | ≈3.4 s | 2026-12-21 本机实测 |
| M3D_spherical_turbo（同网格，dtghost=4） | 前 20 步到 t=5e-10 | 75 s | ≈3 s | 2026-12-21 本机实测（产物事后已 Clear） |
| M3D_spherical_1G_25k（手册） | 470 | — | 手册 CPU 734 s | 手册 ch13 §13.1 |
| 20 群 / 高分辨率算例 | — | — | 每步约为灰体 2–3 倍；整机时相邻级差 2.5–4 倍 | 手册 ch11 §11.5、ch13 §13.1 |

本机（普通工作站，单核）约为手册节点的 2 倍耗时（1592 s vs 734 s）。
未实测的算例数值均为推算（待验证）。

## 10. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建；MG_130k 现场按当日实际查看结果记录 | claude |
| 2026-12-22 | §2 补"密集重试不等于要挂"（ntry 达上限退回更早状态）；§4 补 cputime 两行与 INFO.summary 只计本次进程 | claude |
