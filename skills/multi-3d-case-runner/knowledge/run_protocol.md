---
title: 3D 算例标准运行流程（环境 → 检查 → 启动 → 等待 → 判读 → 报告）
skill: multi-3d-case-runner
category: recipes
source_anchors:
  - MULTI-3D.2026.2/R94:L7-L12
  - MULTI-3D.2026.2/r94/boot-3.2/x.1.path:L4-L8
  - MULTI-3D.2026.2/cases/M3D_spherical_turbo/RUN:L1-L14
  - MULTI-3D.2026.2/r94/CaseManager-1.1/Manager.r:L6-L13
  - MULTI-3D.2026.2/r94/CaseManager-1.1/run_case.r:L17-L24
  - MULTI-3D.2026.2/r94/CaseManager-1.1/run_case.r:L53-L57
  - manual_zh/chapters/ch11_running.tex §11.1
  - manual_zh/chapters/ch11_running.tex §11.2
doc_ref: "manual_zh/chapters/ch11_running.tex §11.1-11.2"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 运行流程
  - 环境
  - ktag
  - Manager2015
  - 启动方式
---

# 3D 算例标准运行流程

> **TL;DR**：设 `$MULTI` 与 PATH → 确认没有残留 ktag / multi3d 进程 →
> `work/Manager2015 RUN <算例目录>`（或 `./RUN`）→ 按估时等待 →
> 以 `rem = terminated` 与 `Allocated memory: ...=0` 判读。

## 1. 环境检查（每次必做）

```bash
export MULTI=$MULTI3D_ROOT
export PATH=$PATH:$MULTI/r94/boot-3.2:.
```

`x.2.library`/`x.2.build` 等命令都在 `$MULTI/r94/boot-3.2`；`.s96_base` 里只有 boot-3.2
是 `pathto` 类型，`x.1.path` 就是把这些目录拼进 PATH（`MULTI-3D.2026.2/r94/boot-3.2/x.1.path:L4-L8`）。
GUI 启动脚本 `R94` 自动做这两步（`R94:L7-L12`），命令行要自己做。
漏设的症状：`x.2.*: command not found`、`r94: not found`。

## 2. 识别算例与跑前检查

3D 算例目录最小集：`*.r`（20 个）+ `RUN` + `DEPENDENCES` + `FILELIST` + `cmp_r`。
跑前三查：

```bash
CASE=$MULTI/cases/M3D_spherical_MG_25k
ls $CASE/ktag 2>/dev/null                        # ① "运行中"标志？
pgrep -x multi3d | while read p; do               # ② 有没有 multi3d 进程在跑、跑的是谁
   echo "$p $(readlink /proc/$p/cwd)"
done
tail -3 $CASE/output 2>/dev/null                  # ③ 日志还在长吗
```

**ktag 在 ≠ 在跑**：进程被杀后 ktag 可能残留（也可能不残留，proceso 正常退出时会删）。
判据以进程为准：`pgrep -x multi3d` 且 `/proc/PID/cwd` 指向该算例目录才算在跑。
确认无进程后 `rm $CASE/ktag` 即可；Manager 看到残留 ktag 会拒绝操作
（报 `Case is assumed to be runing`，`MULTI-3D.2026.2/r94/CaseManager-1.1/run_case.r:L17-L24`）。

## 3. 执行：三种启动方式

| 方式 | 做法 | 特点 |
|---|---|---|
| GUI | `$MULTI/R94` → ProgManager2025 → Launch → Manager2015 → 选算例 → Case→Run | 需 X11；附带编辑/进程/清理功能 |
| Manager 命令行 | `cd $MULTI/work && ./Manager2015 RUN <算例目录>` | 无显示器可用；立即返回，后台继续；编译日志进 `klog`/`klog2`；有 ktag 拒绝（2026-12-21 实测无 DISPLAY 可用） |
| 直接 `./RUN` | `cd <算例目录> && ./RUN` | 最底层，绕过 ktag 检查（RUN 自己会写 ktag）；行为与上一行相同 |

Manager 命令行入口：`MULTI-3D.2026.2/r94/CaseManager-1.1/Manager.r:L6-L13` 按参数分发到 `P_RUN()`/`P_CLEAR()`；
真正执行在 `MULTI-3D.2026.2/r94/CaseManager-1.1/run_case.r:L53-L57`：`chdir(case)` 后 `system("RUN>klog 2>klog2")`，
编译输出收进 klog/klog2 并回显。**注意：两种 RUN 都立即返回**，
`Manager2015 RUN` 打印完编译输出就退出，模拟在 nohup 后台继续。

### 3.1 RUN 脚本逐行解释（十个算例的 RUN 逐字相同）

```bash
# MULTI-3D.2026.2/cases/M3D_spherical_turbo/RUN:L1-L14
x.2.library                 # 1  当前目录 *.r → C → 编译 → lib.a（2026-12-21 实测约 6 s）
if [ $? != 0 ]              # 2
then
   rm ktag                  # 4  编译失败时清理（Manager 先写了 ktag）
   exit                     # 5
fi
x.2.build multi3d           # 8  按 DEPENDENCES 递归收集模块库，链接出可执行文件 multi3d
echo "nada" >ktag           # 10 写"运行中"标志
cat >proceso <<EOF          # 11 生成一行脚本：
/usr/bin/time multi3d>>output 2>>cputime;rm ktag   # 12 日志追加 output，耗时写 cputime，退出删 ktag
EOF
nohup sh proceso &          # 14 后台启动
```

命令行编译一个算例（2026-12-21 实测）：`x.2.library` 约 6 s，
`x.2.build multi3d` 生成可执行文件 `multi3d`。

## 4. 运行时算例目录里的文件

| 文件 | 产生者 | 说明 |
|---|---|---|
| `*.c` `*.o` `*.t` `D.h` | RUN | 翻译/编译中间产物 |
| `lib.a` `multi3d` | RUN | 算例静态库与可执行文件 |
| `klog` `klog2` | Manager/RUN | 编译日志（klog2 常只有一行 ar 输出） |
| `ktag` | RUN/Manager | "运行中"标志；程序正常退出时删除 |
| `proceso` | RUN | 被 nohup 执行的一行脚本 |
| `solid3dA` `solid3dB` | grid_*.r | 两套网格（续算必需，勿删） |
| `RESTART<n>` `k_temporal` | 引擎 | 状态链与原子写临时文件 |
| `output` | 各回调 | 主日志（追加） |
| `output.csv` | ascii_output | 每步诊断量（追加，重试产生重复步号） |
| `B<时间>`、`<时间>`、`<时间>.d` | binary_output | 三维场数据与 2D 兼容目录 |
| `static_cn1` `static_cn2` | binary_output | 两套网格连接关系（勿删） |
| `cputime` | /usr/bin/time | 结束后写入的 user/sys/elapsed |
| `INFO.summary` | cpu 回调 | 结束后写入的 CPU 分项统计 |

## 5. 等待与超时（估算公式，依据见下）

```
预计墙钟 ≈ 步数 × 每步耗时
步数     ≈ 45~50 步/ns × 时长(ns)          # 1G_25k 实测 470 步/10.16 ns
每步耗时 ≈ 3.4 s × (单元数/24178) × (2~3，若 20 群)   # 依据 2026-12-21 实测与手册 §11.5
```

25k 灰体 10 ns ≈ 27 min；同网格 20 群约 1~1.5 h（待验证：MG_25k 本机未完整跑过，
按手册 CPU 2003 s × 2 折算）。脚本等待用轮询：

```bash
for i in $(seq 1 720); do [ ! -f $CASE/ktag ] && break; sleep 10; done   # 最长 2 h
```

## 6. 判读与报告

```bash
grep -c "rem              = terminated" $CASE/output   # ≥1：正常结束
grep "Allocated memory" $CASE/output                    # 末行应为 N-N=0
tail -1 $CASE/output.csv                                # 最后一步的 time/dt/能量
cat $CASE/cputime $CASE/INFO.summary                    # 耗时与 CPU 分项
grep -c "CRASH BY" $CASE/output                         # 步内硬失败的重试次数（1G_25k 实测 20、MG_130k 18）；
                                                       # 段末检查不过的整段重算不打印 CRASH BY
```

1G_25k 判读基准（2026-12-21 实测）：470 步、26:44 墙钟、Total CPU 1592.17 s
（radia 70.05% / hydro 15.00% / laser 12.03% / ale 1.83%）、CRASH BY 20 次全部被引擎消化、
`project to a new grid` 31 次、B 文件 101 个。完整记录见
`../examples/spherical_1G_25k_run.md`；异常信息查 `../knowledge/troubleshooting.md`。

## 7. 与其他部分的耦合

| 方向 | 关联 | 关系 |
|---|---|---|
| 上游 | `$MULTI`/PATH、`work/` 表 | 没有环境变量与材料表连编译/初始化都过不了 |
| 下游 | monitoring_restart / troubleshooting | 运行中监控与异常处理 |
| 侧向 | `../../multi-case-runner`（1D/2D 版） | ktag/判读思想同源，但 3D 用 multi3d、RESTART 链、output.csv |

## 8. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（Manager/run_case/RUN 行为均对照源码与 2026-12-21 实测） | claude |
| 2026-12-22 | §6 澄清 CRASH BY 只计步内硬失败（MG_130k 巡检实测：csv 重复步号远多于 CRASH BY） | claude |
