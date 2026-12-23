---
title: 串行批处理跑多个 3D 算例
skill: multi-3d-case-runner
category: recipes
source_anchors:
  - MULTI-3D.2026.2/r94/CaseManager-1.1/run_case.r:L17-L24
  - MULTI-3D.2026.2/cases/M3D_spherical_turbo/RUN:L1-L14
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L131-L132
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/nextdt.r:L23-L28
  - manual_zh/chapters/ch11_running.tex §11.1
doc_ref: "manual_zh/chapters/ch11_running.tex §11.1"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 批处理
  - 串行
  - 磁盘估算
  - 汇总
---

# 串行批处理跑多个 3D 算例

> **TL;DR**：for 循环逐个 `Manager2015 RUN` → 每个算例轮询等 ktag 消失（带超时）→
> 收集 cputime/INFO.summary 汇总。3D 算例单进程单线程，同机串行最稳；
> **绝不并行跑同一算例**，不同算例并行时停止必须按 PID。

## 1. 为什么串行

- 3D 求解器是单进程单线程（2026-12-21 实测 99%CPU），同机并行多个算例可以吃满多核，
  但互相争内存带宽，每步耗时变慢，收益要自行评估（待验证）；
- **同一算例并行 = 灾难**：两个进程同时往 output 追加、争抢 RESTART 文件（手册 ch11
  §11.1 警告框）；第二次启动会被 ktag 挡住（`MULTI-3D.2026.2/r94/CaseManager-1.1/run_case.r:L17-L24`），但绕过 Manager
  直接 `./RUN` 没有这层保护；
- 批处理里停止/清理一律按 PID + `/proc/PID/cwd`（见 `../knowledge/monitoring_restart.md` §5）。

## 2. 批处理模板（可直接抄）

```bash
#!/bin/bash
# batch_3d.sh — 串行跑多个 3D 算例并汇总
set -u
MULTI3D=${MULTI3D:-$MULTI3D_ROOT}
export MULTI=$MULTI3D
export PATH=$PATH:$MULTI/r94/boot-3.2:.
CASES="M3D_spherical_turbo M3D_spherical_1G_25k M3D_spherical_MG_25k"
TIMEOUT=7200          # 每个算例最长等待秒数，按 §4 估算设

mkdir -p /tmp/m3d_batch_$$
for name in $CASES; do
    c=$MULTI/cases/$name
    [ -d "$c" ] || { echo "skip $name (no dir)"; continue; }
    busy=0                                              # 有本目录的 multi3d 在跑就跳过
    for p in $(pgrep -x multi3d); do
       [ "$(readlink /proc/$p/cwd)" = "$c" ] && busy=1
    done
    [ $busy = 1 ] && { echo "skip $name (already running)"; continue; }
    [ -f $c/ktag ] && { echo "skip $name (stale ktag)"; continue; }
    echo "=== RUN $name $(date +%T) ==="
    ( cd $MULTI/work && ./Manager2015 RUN $c ) > /tmp/m3d_batch_$$/$name.launch 2>&1
    for i in $(seq 1 $((TIMEOUT/10))); do
       [ ! -f $c/ktag ] && break; sleep 10
    done
    if [ -f $c/ktag ]; then echo "!! $name 超时未结束，留在后台"; else
        grep -c "rem              = terminated" $c/output
    fi
done
# 汇总
for name in $CASES; do
    c=$MULTI/cases/$name
    [ -s $c/cputime ] || continue
    printf "%-24s %s | %s\n" "$name" "$(grep elapsed $c/cputime)" \
           "$(grep 'Total CPU' $c/INFO.summary 2>/dev/null)"
done | tee /tmp/m3d_batch_$$.summary
```

要点：`Manager2015 RUN` 立即返回，必须自己轮询 ktag；RUN 内部是
`nohup sh proceso`（`RUN:L1-L14`），退出终端不影响；超时的算例**不要杀**，
留它在后台跑完，只是不再等待。

## 3. 磁盘估算

| 项 | 大小 | 依据 |
|---|---|---|
| `B<时间>` + `<时间>`/`<时间>.d` 帧 | 个数 = times 元素数（0–10 ns @0.1 ns = 101 个）；每帧 1 MB 量级 | 2026-12-21 实测 1G_25k 101 个 B 文件；手册 ch16 §16.3 |
| `RESTART<n>` | 25k 约 2.5 MB/个 ×4；130k 约 9.3 MB/个 ×4 | 2026-12-21 实测（1G_25k 2492463 B；MG_130k 9778927 B）；更高分辨率更大（待验证） |
| `output` / `output.csv` | 十几 MB 以内 | 1G_25k 实测 14476 行 |
| 一个 10 ns 算例总量 | 约 150–300 MB | 上述相加 |

帧数由 `times` 控制（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L131-L132`）：时刻取得太密磁盘线性膨胀。

## 4. 时长估算（排批计划用）

```
每算例墙钟 ≈ 步数 × 每步耗时
步数     ≈ 45~50 步/ns × 时长(ns)                     # 1G_25k 实测 470 步/10.16 ns
每步耗时 ≈ 3.4 s × (单元数/24178) × (2~3，20 群)      # 依据：2026-12-21 实测 + 手册 ch11 §11.5
```

对照手册 CPU 值（ch13 §13.1 表，Xeon Gold 6248）：本机约 ×2。
例：MG_130k 手册 14406 s → 本机估 8 h 量级（待验证，未实测）；
`dtghost` 合理时前期步长受 dtmax 表上界约束（越界默认 1e18，`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/nextdt.r:L23-L28`），
不会因"无限步长"提前跑完——步数估计按 dt 实际演化（output.csv）校准。

## 5. 汇总与判读

- 每算例检查三件：`grep -c "rem              = terminated" output` ≥1、
  `Allocated memory: ...=0`、CRASH BY 不集中在同一时刻；
- 汇总表保留 `/tmp/m3d_batch_$$/....summary` 或写进算例目录旁边的日志文件；
- 归档：算例目录（至少 FILELIST 文件）+ output.csv + INFO.summary（手册 ch16 黄金规则）。

## 6. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建 | claude |
