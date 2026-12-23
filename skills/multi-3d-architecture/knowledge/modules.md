---
title: 3D 相关模块总表与编译链（.s96_base、x.2.*、r24）
skill: multi-3d-architecture
category: reference
source_anchors:
  - MULTI-3D.2026.2/.s96_base:L77-L89,L94,L99,L101,L102
  - MULTI-3D.2026.2/r94/25_dt_engine/MODINFO:L1-L7
  - MULTI-3D.2026.2/r94/boot-3.2/x.2.build:L7-L11,L15-L27,L29
  - MULTI-3D.2026.2/r94/boot-3.2/x.2.libgen:L16,L37,L40
doc_ref: "MULTI-3D_manual_zh.pdf §3.1-§3.3, §15, 附录A"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 模块
  - 编译链
  - r94
  - r24
  - s96_base
---

# 3D 相关模块总表与编译链

> **TL;DR**：3D 程序 = 16 个 3D 专用/相关模块 + kernel/lib 基础设施。`.s96_base` 是"模块登记处"，
> RUN 脚本两步构建（x.2.library → x.2.build multi3d）沿 DEPENDENCES 递归归档 lib.a 后链接；
> 流体/重映等数值内核由 r24（LaTeX 即代码）生成。

## 1. 原理 / 设计动机

沿用 2D 的模块体系（见 multi-architecture skill）：模块是冻结的 tar 包，安装展开到 `r94/<名>` 并登记进
`.s96_base`；算例靠 `DEPENDENCES` 声明依赖，构建脚本递归收集 lib.a。3D 的增量是新增 24/25/26 系列模块
与 r24 翻译器（手册 §3.1-§3.3）。

## 2. 源码实际实现 / 权威定义

### 2.1 16 个 3D 相关模块（MODINFO info 原文，2026-12-22 逐个 cat 核实）

| 模块 | MODINFO info | DEPENDENCES | 职责 |
|---|---|---|---|
| 24_ALE | Multidimensional ALE package | malla-6.0 libA-1.1 X-1.2 | 四面体重叠体积 W 矩阵 + 节点插值 C 矩阵 |
| 25_dt_engine | time-step control engine | Widgets-1.1 libA-1.1 | 引擎 MULTI2025/STEP2025 + 教学程序 |
| 25_grid2d | generation of 2D grids | Widgets-1.1 malla-6.0 m2d-geometry-7.0 | grid2d_hyper/nif 二维截面 |
| 25_grid3d | generation of 3D grids | 25_grid2d | target004/005、G3D_SALE1、G3D_extrude |
| 26_corekit | general purpose routines | libA-1.2 26_Radia mgs-4.1 X-1.3 | 表读取/插值、拓扑、流体、FBF 重映、哈希 |
| 26_Radia | 3D radiation Sn algorithm | libA-1.2 | R26_transport/SSI/radia_reflex |
| heat-1.0 | heat transport modeule form Multi3D | libA-1.0 | heat_matrix/heat_classical |
| ray-2.2 | Multi purpose ray tracing package | libA-1.1 | ray_2011_data/ray_2011（折射、对称面反射） |
| multi_data-2.3 | Data multi files (m1d,m2d,multifs) I/O (corrected) | libA-1.2 | B<时间>/<t>.d 读写 |
| 26_EOSOPA | generate standard EOS and opacity tables for MULTI-3D.2026 | libA-1.2 mpqeos-0.2 snop-0.2 | Generate_Standard_Tables |
| mpqeos-0.3 | Equation-of-State table generation (revised) | （无 DEPENDENCES 文件） | A. Kemp 的 EOS 程序 MULTI 适配 |
| snop-0.2 | SNOP program adapted to MULTI environment | lib-4.1 | K. Eidmann 不透明度程序适配 |
| 26_M3DPPS | Postprocessors for MULTI-3D.2026.1 | Widgets-1.1 Widgets-1.3 mgs-4.1 multi_data-2.2 25_grid3d | scanoutput、对称性分析等 |
| mpp26-2.2 | Graphic Post-Processor #26 version 2.2 | Widgets-1.1 mgs-4.0 rgl-4.0 | mpp26_22 三维图形后处理 |
| 26_r24 | Computer language r24 | libA-1.2 | r24→r94 翻译器（r94_006.r） |
| 26_MULTI-3D.1 | MULTI-3D installation procedures and documentation (corrected) | （无 DEPENDENCES 文件） | 安装脚本、算例 tar、英文手册 |

每个模块的锚点写法统一为 "MULTI-3D.2026.2/r94/模块目录/MODINFO" 加起止行号（行数因模块而异，如
`MULTI-3D.2026.2/r94/25_dt_engine/MODINFO:L1-L7`、`MULTI-3D.2026.2/r94/26_EOSOPA/MODINFO:L1-L5`、
`MULTI-3D.2026.2/r94/ray-2.2/MODINFO:L1-L6`、`MULTI-3D.2026.2/r94/26_MULTI-3D.1/MODINFO:L1-L6`）。
注：mpp26-2.2 的 MODINFO 里 `name=mpp26-2.1`（旧名未改，info 才写 2.2）。

### 2.2 .s96_base 的 3D 条目与别名

```text
# MULTI-3D.2026.2/.s96_base:L77-L89,L94,L99,L101,L102
default:$MULTI/r94/24_ALE:24_ALE:
default:$MULTI/r94/25_dt_engine:25_dt_engine:
default:$MULTI/r94/25_grid2d:25_grid2d:
default:$MULTI/r94/25_grid3d:25_grid3d:
default:$MULTI/r94/26_corekit:26_corekit:
default:$MULTI/r94/26_Radia:26_Radia:
default:$MULTI/r94/heat-1.0:heat-1.0:
default:$MULTI/r94/multi_data-2.3:multi_data-2.3:   ← 另有 2.2/2.1/2.0 三个别名（L85-L87）
default:$MULTI/r94/ray-2.2:ray-2.2:                  ← 另有别名 ray-2.1（L89）
default:$MULTI/r94/26_EOSOPA:26_EOSOPA:              ← L94
default:$MULTI/r94/mpp26-2.2:mpp26-2.2:              ← L99
default:$MULTI/r94/26_M3DPPS:26_M3DPPS:              ← L101
default:$MULTI/r94/26_r24:26_r24:                    ← L102
```
另有 mpqeos-0.3（L95，别名 mpqeos-0.2）、snop-0.2（L97）、26_MULTI-3D.1（L76）。`default:`/`alias:`
前缀即 2D 体系同名机制（x.0.find 查询，别名让旧 DEPENDENCES 继续可用）。

### 2.3 编译链（r94 → C → gcc → lib.a → multi3d）

```bash
# MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/RUN:L8-L14
x.2.build multi3d

echo "nada" >ktag
cat >proceso <<EOF
/usr/bin/time multi3d>>output 2>>cputime;rm ktag
EOF
nohup sh proceso &
```
RUN 第 1 行是 `x.2.library`（翻译+编译+打包 lib.a，失败则第 4 行 `rm ktag` 并退出）。
- `MULTI-3D.2026.2/r94/boot-3.2/x.2.library:L12` 调 `x.2.libgen r94 $dir`；`x.2.libgen` 从 kernel-4.4 复制 `D.h`（L16），
  对每个 .r 跑翻译器（r94→.c+.t），`x.sys.compile`（L37，`gcc -c -O -DLinux`，
  `MULTI-3D.2026.2/r94/boot-3.2/x.sys.compile:L4`）与 `x.sys.archive`（L40，`ar r lib.a`，
  `MULTI-3D.2026.2/r94/boot-3.2/x.sys.archive:L4`）。
- `MULTI-3D.2026.2/r94/boot-3.2/x.2.build:L7` 调 `x.2.linklist` 递归收集依赖（沿 DEPENDENCES，
  `MULTI-3D.2026.2/r94/boot-3.2/x.2.linklist:L22-L27`）；L11 生成入口符号 `_multi3d0`；L15-L27 用
  heredoc 生成 8 行 main.c（DStart/DLibera/DStop）；L29 调 `x.sys.ld`（`gcc -o multi3d ... -lX11
  -lgfortran -lm`，`MULTI-3D.2026.2/r94/boot-3.2/x.sys.ld:L4`），L36 `rm main.c`。
- `MULTI-3D.2026.2/r94/boot-3.2/x.1.path:L4-L8` 从 `.s96_base` 的 `pathto:` 行拼 PATH；`R94:L7-L20` 是 GUI 总入口。
- PATH 设置方式与 2D 相同：`export PATH=$PATH:$MULTI/r94/boot-3.2:.`。

### 2.4 编译产物

算例目录经一次 RUN 后，每个 .r 旁边多出 .c（翻译结果）、.o、.t（接口清单），目录里多出
`D.h`、`lib.a`、可执行文件 `multi3d`（可对照已构建过的模块目录
`MULTI-3D.2026.2/r94/25_dt_engine/`，其中 hydro.c/hydro.o/hydro.t/D.h/lib.a 齐全）。均可删除，
下次 RUN 重建。手册 §3.3 另称有编译日志 klog/klog2——3D 树脚本中未见引用，**待验证**。

### 2.5 r24：文档即代码

26_r24 的 `r94_006.r` 是"LaTeX 里的算法 → r94/C"翻译器（安装脚本注释即 "install translator r24 -> r94"，
`MULTI-3D.2026.2/r94/26_MULTI-3D.1/scripts/install_MULTI-3D.2026.2.sh:L173-L177`）。生成的代码头注明来源，
例如 `MULTI-3D.2026.2/r94/26_corekit/r24_FBF.r:L2-L5`：
`generated by compiler [26_r24]/r94_006.r ... source : .../r24code/r24_FBF.tex`。
26_corekit 的 r24_hydro_001/r24_plasma_001（拉氏流体、激光吸收/热导率）与 r24_FBF（FBF 重映内核）
均出自 `MULTI-3D.2026.2/r94/26_corekit/r24code/` 下的同名 .tex/.pdf。函数级参考见手册 §15
（按模块的完整签名表）与附录 A（64 个模块一句话总表）。

## 3. 要点速查

- 模块四件套 MODINFO/DEPENDENCES/FILELIST/LOCK 的语义与 2D 完全相同（手册 §3.1 表）。
- 算例依赖 8 个模块：multi_data-2.2、ray-2.2、heat-1.0、24_ALE、25_dt_engine、26_Radia、26_corekit、
  25_grid3d（DEPENDENCES 全文）。
- 算例不属于模块数据库：不在 .s96_base 登记，随建随删（手册 §3.2）。

## 4. 典型用法

```bash
export MULTI=$MULTI3D_ROOT
export PATH=$PATH:$MULTI/r94/boot-3.2:.
cd $MULTI/r94/25_dt_engine && x.2.build hydro      # 单独构建引擎教学程序（Sod 激波管）
x.0.find 26_Radia                                   # 查模块安装路径
```

## 5. 与其他部分的耦合

| 方向 | 关联部分 | 关系 |
|---|---|---|
| 上游 | kernel-4.4/lib-4.3/libA-1.2 | D.h 头文件与基础库 |
| 下游 | cases/M3D_* | DEPENDENCES 指向上表模块 |
| 工具 | 26_M3DPPS、mpp26-2.2 | 消费 multi_data 格式的输出 |

## 6. 常见错误

| 错误信息 | 原因 | 修复 |
|---|---|---|
| `can't translate X.r` | r94 语法错误 | 看 output/klog 报错行；修改后重跑 RUN |
| `module X not installed`（x.2.linklist） | DEPENDENCES 里的名字不在 .s96_base | x.1.install 对应模块或补别名 |

## 7. 已知陷阱 / 与文档的差异

- mpp26-2.2 的 MODINFO `name=` 字段仍是 mpp26-2.1（登记名以 .s96_base 为准）。
- heat-1.0 的 info 拼写 "modeule form Multi3D" 为原文错字，cdate 2008（老模块复用）。
- 手册附录 A 称 .s96_base 登记了 64 个模块；以 `grep -c '^default:\|^alias:' .s96_base` 实测为准。

## 8. 延伸阅读

- 相关条目：`knowledge/overview.md`（目录结构）、`knowledge/case_anatomy.md`（DEPENDENCES 消费方）
- 手册：§3（系统）、§15（函数级参考）、附录 A；r94 语言手册 `r94/26_MULTI_documents/2009_r94_manual.pdf`

## 9. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建 | claude |
