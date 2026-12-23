---
title: MULTI-3D 后处理踩坑摘要（现象/根因/处理/档案）
skill: multi-3d-postproc
category: pitfalls
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/ascii_output.r:L21-L28
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/ascii_output.r:L89-L91
  - MULTI-3D.2026.2/r94/lib-4.3/IO.r:L621-L622
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L91-L93
  - MULTI-3D.2026.2/r94/CaseManager-1.1/run_case.r:L18-L23
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/binary_output.c:L109-L115
doc_ref: "MULTI-3D_manual_zh.pdf §12.1、§11.3"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 踩坑
  - output.csv
  - r94A
  - ktag
  - 续算
---

# MULTI-3D 后处理踩坑摘要

> **TL;DR**：重复步、float32/int64 头、把 `~` 误读成子串匹配、ktag 残留是四个高发坑；
> 另有三个一句话级提醒（static_cn 选择、空壳目录、续算无表头）。

## 1. 原理 / 设计动机

本表汇总 3D 后处理中已被源码级定位或实测复现的坑。详细档案由主 agent 维护在
`agent/pitfalls/`（下表"档案"列只给文件名）；本文件给出速查版与源码锚点。

## 2. 踩坑摘要表

| 现象 | 根因 | 处理 | 档案 |
|---|---|---|---|
| output.csv 同一步号出现多行，曲线有毛刺/重复点 | 失败的那一步不写行（ascii_output.r 的 res.code==2 分支打 "CRASH BY" 后直接 `return`，`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/ascii_output.r:L21-L28`）；但一个段里**已经成功的前几步各写了一行**，整段重算后同一步号再写一次（重复的行是被接受之前的作废结果） | 每个步号只取最后一条；GUI 用 scanoutput 的 Select valid steps（MULTI-3D.2026.2/r94/26_M3DPPS/scanoutput.r:L273） | m3d-output-csv-duplicated-steps.md |
| 自己写的 r94A 解析器读出乱码/数量错位 | 每项头部是 `fwrite(&tipo,sizeof(long),...)`，x86_64 的 long=8 字节（`MULTI-3D.2026.2/r94/lib-4.3/IO.r:L621-L622`）；且 B 文件数组经 real() 转换是 float32（MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L55） | 头用 `<qq`（2×int64）；数组按 float32 读；结构首元素是成员名目录 | m3d-r94a-float32-int64-headers.md |
| 误读 binary_output.r 的变量名过滤，以为“变量名含字母 r 就不会进 \<时间\>.d”，于是给新变量取别扭的名字 | 写目录时 `if(name ~ "rho") 写 0:0；else if(name ~ "r") nada；else 写 0`（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L91-L93`）。r94 中缀 `~` 编译为 **LexEq 精确字符串相等**（编译产物证据：`MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/binary_output.c:L109-L115` 配合 L43-L44 的常量表 c[11]="rho"、c[12]="r"），因此**只有名字恰为 "r" 的变量被跳过**；实测 Tr 正常出现在 .d 中 | 新变量只需避开与现有变量同名（r、rho、T…）；读 r94 的 `~` 一律当作 `==` | r94-tilde-is-exact-string-equality.md |
| Manager RUN 报 "Case ... is assumed to be runing"，实际进程已死 | 崩溃/被 kill 后 ktag 残留；run_case.r 见 ktag 即拒绝（`MULTI-3D.2026.2/r94/CaseManager-1.1/run_case.r:L18-L23`） | `pgrep -x multi3d` 确认无进程后 `rm <算例>/ktag`（手册 §11.2） | m3d-ktag-stale-blocks-manager.md |

## 3. 一句话级提醒

1. **B 文件用哪个 static_cn？** 读 B 文件的 cn 成员（是文件名字符串，MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L62-L73
   按 gridid 写成 static_cn1/2）。本算例（1G_25k）实测：B0–B2.1e-09 → static_cn1
   （5634 节点/24178 单元），B6e-09 起 → static_cn2（5953/25747）；切换发生在 2.1–6 ns
   之间的重网格。"前期 cn1、后期 cn2"只是本算例经验，通用规律**待验证**。
2. **\<时间\>.d 与 \<时间\> 里没有数据**：MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L91-L93 写的是 0 / 0:0 占位，
   实测文件恒为 52 字节；真实场数据只在 B\<时间\> 里。别用 2D 工具去读它的"值"。
3. **续算后 output.csv 没有新表头**：表头只在 `state1.time==0` 写（MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/ascii_output.r:L89-L91），
   续算段第一行起直接追加数据、列序不变（手册 §11.3）；表头判断别按行号硬编码。
4. **pandas 读 output.csv 时列名 `dt` 撞 `.dt` 访问器**：`r.dt` 报
   `Can only use .dt accessor with datetimelike values`，逐行取值写 `r['dt']`（2026-12-22 实测）。
   去重 + 整靶换算 + 出版图已封装在 `tools/plot_3d_history.py`（`python_recipes.md` §3.9）。
5. **没跑过的算例没有运行产物**：`solid3dA/B`、`static_cn*`、`B<时间>`、`output*` 都是运行后才生成的；
   `M3D_spherical_MG_25k` 目录里只有源文件。手册曾把 1G_25k 的区域表和网格图记在它名下，已更正。
6. **两套 matplotlib**：导入 `Axes3D` 报 `No module named 'matplotlib.tri.triangulation'` 时用 `python3 -s`；
   `make_figs.py` 已内置这个自检重启。

## 4. 典型用法

遇到新现象：先在 output 找 CRASH BY / rem 行（对应 MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/ascii_output.r:L21-L28 的打印），
再对照上表根因列定位源码；处理动作写回 agent/pitfalls/ 对应档案并更新本表。

## 5. 与其他部分的耦合

| 方向 | 关联部分 | 关系 |
|---|---|---|
| 上游 | 25_dt_engine | 重试/段机制是重复步与 RESTART 行为的根源 |
| 下游 | python_recipes.md §3.5 | 重复步的 Python 处理配方 |
| 下游 | gui_workflow.md | ktag 残留影响 GUI RUN 入口 |
| 治理 | agent/pitfalls/m3d-*.md | 详细档案（由主 agent 写入） |

## 6. 常见错误

| 错误信息 | 原因 | 修复 |
|---|---|---|
| `Case ... is assumed to be runing` | ktag 残留 | rm ktag |
| 曲线 time 轴出现平台/锯齿 | 重复步未剔除 | 见 §2 第一行 |
| 自制读取器在 RESTART 上崩 | 头宽/float32 误判 | 见 §2 第二行 |
| `Can only use .dt accessor with datetimelike values` | 列名 `dt` 撞 pandas 访问器 | 写 `r['dt']`，见 §3 第 4 条 |
| `No module named 'matplotlib.tri.triangulation'` | 两套 matplotlib 不配套 | `python3 -s`，见 §3 第 6 条 |

## 7. 已知陷阱 / 与文档的差异

- 陷阱库档案 `r94-tilde-is-exact-string-equality.md` 记录了本次升级时的一个真实误读：
  一开始按“变量名含字母 r 会被跳过”写了结论，经编译产物核实 `~` 是精确相等（LexEq），
  只有恰名 "r" 的变量被跳过。以本文件 §2 第三行的措辞为准。
- scanoutput 的 valid_steps 具体算法未逐行核对（仅确认其存在与用途，MULTI-3D.2026.2/r94/26_M3DPPS/scanoutput.r:L273），
  细节**待验证**。

## 8. 延伸阅读

- 相关条目：`overview.md` §6、`data_formats.md` §6、`python_recipes.md` §6
- 手册：MULTI-3D_manual_zh.pdf §11.2（监控/健康度）、§11.3（停止与重启）

## 9. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（LexEq 语义经编译产物 binary_output.c 核实） | claude |
| 2026-12-22 | 补 pandas `dt` 列名坑（§3 第 4 条、§6） | claude |
| 2026-12-22 | 补"没跑过的算例没有运行产物"与"两套 matplotlib"（§3 第 5、6 条，§6） | claude |
