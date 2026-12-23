---
title: 第一次跑 MULTI-3D：安装检查 → 灰体完整算例 → 多群算例
skill: multi-3d-case-runner
category: recipes
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/output:L14-L31
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/output:L14470-L14476
  - MULTI-3D.2026.2/cases/M3D_spherical_turbo/parameters.r:L105-L105
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L86-L87
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/cputime:L1-L2
  - manual_zh/chapters/ch02_install.tex §2.6
  - manual_zh/chapters/ch02_install.tex §2.7
  - manual_zh/chapters/ch13_cases.tex §13.3
doc_ref: "manual_zh/chapters/ch02_install.tex §2.6-2.7; manual_zh/chapters/ch13_cases.tex §13.3"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 安装检查
  - turbo
  - 灰体
  - 多群
  - 首次运行
---

# 第一次跑 MULTI-3D（三步走）

> **TL;DR**：`M3D_spherical_turbo`（几分钟，验安装）→ `M3D_spherical_1G_25k`
> （约半小时，练全流程）→ `M3D_spherical_MG_25k`（约 1–1.5 h，体会多群）。
> 每步的判读命令与"出问题去哪查"如下。禁止并行跑同一算例。

## 0. 环境检查（每步开始前）

```bash
export MULTI=$MULTI3D_ROOT
export PATH=$PATH:$MULTI/r94/boot-3.2:.
which x.2.library x.2.build    # 两个都能找到才继续
ls $MULTI/work/DT.eos.data     # 材料表在（缺表见手册 §2.8：进 work/ 跑 Generate_Standard_Tables）
```

## 1. 安装检查：M3D_spherical_turbo

```bash
cd $MULTI/work && ./Manager2015 RUN $MULTI/cases/M3D_spherical_turbo
# 立即返回；编译输出此时已打印/存 klog。观察：
tail -f $MULTI/cases/M3D_spherical_turbo/output
```

预期日志标志（顺序，锚点是 1G_25k 同结构日志的行号，turbo 同型）：

1. 版本横幅 `MULTI-3D version February 2026` + 主机信息；
2. 网格统计 `3D cells = 24178` / `solid3dB cells = 25747`、`materials = 5`
   （对应 `output:L14-L31`）；
3. 逐个 `loaded table DT.eos.data` …；
4. `compute() ---` time 从 0、dt = 2e-11 开始步进。

时长预期：2026-12-21 实测 turbo 前 20 步（到 t=5e-10）75 s；全程 0–5 ns 约 4–6 分钟
（依据：手册 CPU 120.75 s × 本机约 2 倍系数，见 ch13 §13.1 表注）。turbo 是 `dtghost=4`（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L105`）的"不看能量"快跑，**只验流程不验物理**。

判读：

```bash
T=$MULTI/cases/M3D_spherical_turbo
grep -c "rem              = terminated" $T/output && grep "Allocated memory" $T/output | tail -1
# ↑ 前者 ≥1、后者 N-N=0
```

出问题去哪查：编译错 → klog/klog2；运行错 → `../knowledge/troubleshooting.md`；横幅/表加载缺项 → 手册 ch02 §2.8。

## 2. 第一次完整计算：M3D_spherical_1G_25k（灰体）

```bash
cd $MULTI/work && ./Manager2015 RUN $MULTI/cases/M3D_spherical_1G_25k
tail -f $MULTI/cases/M3D_spherical_1G_25k/output      # 或定期 tail -1 output.csv
```

时长预期：26 min 44 s（2026-12-21 实测 470 步；手册 CPU 734 s，本机 1592 s，
`cputime:L1-L2` = `1386.24user 213.18system 26:44.40elapsed 99%CPU`）。
期间可以随时看结果（B 文件逐帧落盘）。

判读基准（全部为 2026-12-21 实测值）：

```bash
C=$MULTI/cases/M3D_spherical_1G_25k
grep -c "rem              = terminated" $C/output   # ≥1（正常结束）
grep -c "CRASH BY" $C/output                         # 20（全部被引擎重试消化，正常）
grep -c "project to a new grid" $C/output            # 31
tail -1 $C/output.csv                                # step 470，t=1.01575e-08
cat $C/INFO.summary $C/cputime                       # Total CPU 1592.17 s；26:44.40elapsed
grep "Allocated memory" $C/output                    # N-N=0
ls $C/B* | wc -l                                     # 101（times 101 个时刻）
```

出问题去哪查：CRASH BY 集中在同一时刻或 dtB=-1 频繁 →
`../knowledge/troubleshooting.md` §1/§3；想中途停 →
`../knowledge/monitoring_restart.md` §5（按 PID，勿 pkill）。

## 3. 第一次多群：M3D_spherical_MG_25k

```bash
cd $MULTI/work && ./Manager2015 RUN $MULTI/cases/M3D_spherical_MG_25k
```

配置差异只有 `parameters.r`：`ng=20`、`ngflag=1`（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L86-L87`，
奇偶群交替省约一半辐射机时）。时长预期：本机约 1–1.5 h（依据：手册 CPU 2003 s × 约 2 倍系数；**待验证**——本机未完整跑过 MG_25k）。

判读：

```bash
C=$MULTI/cases/M3D_spherical_MG_25k
grep -c "rem              = terminated" $C/output    # ≥1
diff <(grep -E 'ng|ngflag' $MULTI/cases/M3D_spherical_1G_25k/parameters.r) \
     <(grep -E 'ng|ngflag' $C/parameters.r)           # 确认只差群数两行
grep -n "Reduced group boundaries" $C/output          # 实际群结构以表加载为准（ng 会被覆盖）
CASE=$C python3 -c 'import csv,os;rows={};[rows.__setitem__(int(r["step"]),r) for r in csv.DictReader(open(os.environ["CASE"]+"/output.csv"),delimiter=";") if r.get("step")];print(len(rows),"valid steps; last time",rows[max(rows)]["time"])'
```

对照点：与 1G_25k 相比，激光注入相同（同一 beams 文件归一），差异应出现在
辐射温度与内爆轨迹上——这正是"体会多群影响"的观察对象（手册 ch13 §13.3）。
出问题去哪查：`nu tables differ` / 表越界 → `../knowledge/troubleshooting.md` §1。

下一步：分辨率收敛 60k → 130k（或 NIF 140k → 316k）放批处理节点（`batch_run.md`）；
改算例参数见 `customize_case.md`；完整运行档案见 `../examples/spherical_1G_25k_run.md`。

## 4. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（时长基准为 2026-12-21 实测 + 手册表） | claude |
