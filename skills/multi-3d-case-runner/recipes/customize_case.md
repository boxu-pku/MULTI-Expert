---
title: 定制一个 3D 算例（以 M3D_spherical_MG_25k 为母本）
skill: multi-3d-case-runner
category: recipes
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/beams_hybrid.r:L18-L21
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/beams_hybrid.r:L34-L36
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L131-L132
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L57-L58
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L134-L143
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L91-L93
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/ascii_output.r:L42-L56
  - MULTI-3D.2026.2/r94/CaseManager-1.1/clear_case.r:L73-L86
  - manual_zh/chapters/ch16_customize.tex §16.1
doc_ref: "manual_zh/chapters/ch16_customize.tex §16"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 定制算例
  - 激光能量
  - 输出变量
  - 诊断列
---

# 定制一个 3D 算例（母本：M3D_spherical_MG_25k）

> **TL;DR**：复制最接近的算例 → 先删复制来的 ktag → CLEAR → 只改
> `beams_*.r`（能量/脉冲）、`parameters.r`（时长/ALE）、`binary_output.r`/
> `ascii_output.r`（输出）→ diff 核对 → 短 times 试跑 → 上完整配置。

## 1. 复制与清理

```bash
export MULTI=$MULTI3D_ROOT
export PATH=$PATH:$MULTI/r94/boot-3.2:.
cd $MULTI/cases && cp -r M3D_spherical_MG_25k MyCase
cd MyCase && rm -f ktag        # 关键：母本若在跑，复制来的 ktag 会让 Manager 拒绝操作
$MULTI/work/Manager2015 CLEAR $MULTI/cases/MyCase     # 或 find 等价命令（monitoring_restart §7）
ls                             # 应只剩 *.r RUN DEPENDENCES FILELIST cmp_r
```

CLEAR 按 FILELIST 保留源文件、删掉其余一切（`MULTI-3D.2026.2/r94/CaseManager-1.1/clear_case.r:L73-L86`）。
算例不需要登记，目录就是算例。

## 2. 改激光能量与脉冲（beams_hybrid.r）

```bash
# MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/beams_hybrid.r:L18-L21（脉冲表，N221204）
    time =  0:0.1:0.3:0.4:0.7:0.8:1.3:1.8:2.3:2.7:3.2:3.4:3.8:3.9:4.1:4.2:4.4:
            4.5:5:5.3:5.4:6.8:7.7:8:8.1:8.3:8.5:8.8:9.1:9.2:9.4;
    power = 0:6:6:12:49:58:56:30:30:36:74:79:80:85:104:134:167:211:371:426:
            437:440:446:439:421:378:275:204:147:125:0;
# MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/beams_hybrid.r:L34-L36（梯形积分 + 归一）
    energy = sum((cut_first(power) + cut_last(power)) *
                 (cut_first(time)  - cut_last(time))) / 2;
    power = power/energy[#energy]*3e+13;
# ↑ 只改 3e+13（erg）：2 MJ 写 2e+13
```

- 改形状：增删 `time`/`power` 的点，**两张表点数必须相同、时间递增**；
- 入射角 `angle`、光斑 `fwhm`、瞄准点 `r`、光线数 `num`/`m` 都在同文件；
- NIF 母本改 `beams_NIF.r` 同位置（归一行在其 L36，2.05e+13）。

## 3. 改模拟时长（parameters.r）

```bash
# MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L131-L132
    times1 = (0 ... 100)/100*1e-08;    $ 0–10 ns 每 0.1 ns；改 12 ns 写 (0 ... 120)
    struct(param, <times>, times1);
# MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L57-L58（ALE 窗口连带推后）
    struct(param, <aleoff>, double(9.0e-9));   $ 时长延长时相应推后，如 11.0e-9
```

max(times) 就是结束时刻；帧数 = times 个数 = B 文件个数（磁盘见 `batch_run.md` §3）。
`dtinit`/`dtfactor` 在文件里写了两次，后一行生效，别改错行。

## 4. 增加输出变量（binary_output.r）

```bash
# MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L134-L143（select_output，节选）
    s = struct();
    struct(s, <r>,    state.r);
    ...                                   $ 中间省略 T/Tr/depo/rho/zeff/int 与 f1–f8 材料分数
# ↑ 新增变量照 struct(s, <X>, ...) 格式插在 return 之前，如
#   struct(s, <P>,  thermo.press);   $ 单元压力 (dyn/cm2)
#   struct(s, <ne>, thermo.ne);      $ 电子数密度 (cm-3)
```

- 值必须是节点长度或单元长度的数组（后处理按长度区分）；变量名只需避免与现有变量**同名**
  （`r`、`rho`、`T`…）：写 `<时间>.d` 目录文件时用精确相等跳过坐标 r
  （`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L91-L93`）。r94 的 `~` 是字符串
  **精确相等**而不是子串匹配，`press`、`ne` 这类名字不受影响（见
  `agent/pitfalls/r94-tilde-is-exact-string-equality.md`）；材料分数最多 8 个（`f1`–`f8`）。

## 5. 增加诊断列（ascii_output.r）

```bash
# MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/ascii_output.r:L42-L56（列即列表，节选）
    list = [];
    list <- ["step",       state2.step];
    ...                                     $ 中间省略 time/dt/mode/enint/.../hash 等 12 行
    list <- ["maxT",   max(state2.te)];      $ ← 新增：本步最高电子温度
    list <- ["maxrho", max(thermo2.rho)];    $ ← 新增：本步最大密度
```

值必须是标量；列表每一项同时进 `output` 日志与 `output.csv`。**改过列以后必须删旧
`output.csv`**（旧表头与新数据不一致，追加写入会错位）。

## 6. 编译、试跑、核对

```bash
./RUN && sleep 20 && head -80 output
for f in *.r; do diff -q $f ../M3D_spherical_MG_25k/$f; done   # 改动应只在预期文件
```

核对三处：网格统计与母本相同（`3D cells = ...` 没变）；日志 `beams_hybrid()` 段的
能量行是归一前的值（正常），但 `output.csv` 前几行 `laserin` 应按能量比例缩小；
新增 `maxT`/`maxrho` 出现在日志里。先短 times（如 `(0 ... 10)/10*1e-9`）试跑通再上完整配置。

## 7. 黄金规则

1. 只复制算例来改，不碰 `r94/` 模块与自带基准算例；每次只改一处，turbo 式设置先跑通；
2. 改完用 diff 核对范围；改过两个 output 文件后删旧输出；
3. 存档算例目录（至少 FILELIST 内文件）+ `output.csv` + `INFO.summary` 以便复现。

## 8. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（所有行号对照 MG_25k 源文件核实） | claude |
