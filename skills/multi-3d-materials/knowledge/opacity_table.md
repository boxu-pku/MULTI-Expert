---
title: SNOP 多群不透明度表 .opa / .opa.data — 子表序列、群结构、加载与插值
skill: multi-3d-materials
category: reference
source_anchors:
  - MULTI-3D.2026.2/r94/26_corekit/LoadMF.r:L1-L54
  - MULTI-3D.2026.2/r94/26_corekit/load_opacity.r:L171-L188
  - MULTI-3D.2026.2/r94/26_corekit/load_opacity.r:L188-L334
  - MULTI-3D.2026.2/r94/26_corekit/load_opacity.r:L352-L361
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L147-L242
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L278-L328
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L337-L346
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L86-L87
  - MULTI-3D_manual_zh.pdf §7.4.1
doc_ref: "MULTI-3D_manual_zh.pdf §8.3, §7.4.1"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - SNOP
  - 不透明度
  - 多群
  - Planck
  - Rosseland
  - EPS
  - free-free
---

# SNOP 多群不透明度表 .opa / .opa.data

> **TL;DR**：`.opa` 是"传统 MULTI 格式"子表序列（类型串 PLANCK M / ROSSELAND M / EPS M，60 字符头、15 字符定宽）。Au 60 个子表=20 群×3 类，HDC 40 个（LTE 无 EPS）；表统一 1–5000 eV 20 群、20×20 温密网格。算例侧 `load_opa_table` 只加载一次并可合并到 ng 群，`opa_material` 逐群插值或用解析自由—自由。

## 1. 原理 / 设计动机

不透明度由 Eidmann 的 SNOP 程序（`r94/snop-0.2`，见 SNOP.MANUAL §1：读 SNOP.INPUT，输出
SNOP.TAB= MULTI 格式表 + SNOP.INHALT= 参数回显）预先生成，运行期只做插值。文件是
`LoadMF` 定义的传统 MULTI 格式——字节级规范（60 字符头、15 字符定宽、f1f2 行、-INF/NAN
容错）**见 multi-eos-format skill 的 mgo 条目（mgo_sgo_format.md），此处不重复**；3D 侧的
权威描述是 `MULTI-3D.2026.2/r94/26_corekit/LoadMF.r:L1-L54` 的 `$$` 文档。

## 2. 子表内容与单位

每个子表（class=`<mgo>`）：

| 字段 | 含义 | 单位 |
|---|---|---|
| type | 15 字符类型串：`PLANCK M`、`ROSSELAND M`、`EPS M` | — |
| id | 15 字符标识（SESAME 风格编号，如 27004000） | — |
| f1, f2 | 本群光子能量下/上界（第二行前两个 15 字符字段） | eV |
| lr[NR] | log10 密度 | g/cm³ |
| lt[NT] | log10 温度 | eV |
| lo[NT×NR] | log10 不透明度（温度主序） | cm²/g（EPS 为无量纲） |

本机实况（2026-12-22 `grep -c` 核实）：`Au.opa` 60 个子表（PLANCK/ROSSELAND/EPS 各 20）、
`HDC.opa` 40 个（无 EPS，EQ=0 LTE）、`U.opa.data`、`W.opa.data` 各 60 个。
网格规模 NT=NR=20、NG=20，密度 1e-6–100 g/cm³、温度 1e-3–100 keV、光子能量 1e-3–10 keV
（generate_opacity_table.r 的 Au() 参数结构，L288 起：NT/NR/NG L315-L321、RHO1/RHO2
L327-L330、T1/T2 L333-L336、X1/X2 L339-L342；HDC() 结构同构，L119 起）。

**20 群边界（eV，Au.info "GROUP BOUNDARIES" 实况，与 FG 数组一致）**：
1–10、10–50、50–100、100–150、150–250、250–400、400–550、550–700、700–900、900–1200、
1200–1600、1600–2000、2000–2200、2200–2400、2400–2600、2600–2800、2800–3100、3100–3500、
3500–4000、4000–5000。即 1–5000 eV 共 20 群（manual_zh §7.4.1 tab:groups 同表）。

## 3. 读取、合并与插值（26_corekit）

| 函数 | 锚点 | 要点 |
|---|---|---|
| load_opacity | `MULTI-3D.2026.2/r94/26_corekit/load_opacity.r:L171-L188` | 文档 L171-L176 + 兼容包装 L182 |
| 整理 | `MULTI-3D.2026.2/r94/26_corekit/load_opacity.r:L188-L334` | 按 type 串挑三类子表→convert_to_mg 合并成 nu/lr/lt/lplanck/lross/leps；清洗 nan（置 3）、EPS 零值（<2e-18 置 1）；lr/lt/nu 一致性校验 |
| get_opacity | `MULTI-3D.2026.2/r94/26_corekit/load_opacity.r:L120-L135`（实现 L135-L168） | 对指定 group 双线性插值 log10 值，返回 10^lplanck、10^lross、10^leps（无 EPS 时 eps=1） |
| reduce_opacity | `MULTI-3D.2026.2/r94/26_corekit/load_opacity.r:L352-L361`（实现 L361-L474） | 把相邻 size 个群合并：Planck 平均按 Planck 权重、Rosseland 按辐射权重 |

越界行为与 EOS 表不同：load_opacity 内部 C 例程 `_find2` 把低于下限/高于上限的值**夹取到边界**
（x≤tab[0]→1、x≥tab[n-1]→m），不报错（MULTI-3D.2026.2/r94/26_corekit/load_opacity.r:L627-L628）。

## 4. 算例侧：load_opa_table 与 opa_material

关键位置（均在 `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r`）：

| 功能 | 锚点 | 说明 |
|---|---|---|
| 只加载一次 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L153-L154` | hook(<group_boundaries>).nu 已存在即 return |
| 加载并回显 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L180-L183` | `$MULTI/work/` + `loaded table X.opa` |
| 合并到 ng 群 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L200-L201` | `size = ceil((#table.nu-1)/ng); reduce_opacity(table, size)` |
| 群边界一致性 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L208-L219` | 不同材料群数或边界不同 → `nu tables differ (1)/(2)` |
| 无表时默认群边界 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L229` | `nu = 1:5000`（单群，灰体算例走这里） |
| 解析自由—自由 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L284-L294` | opamode==`<free>`（DT/He），eps=1 |
| 查表 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L305` | `get_opacity(tables.opa, rho, temp, group)` |
| U 低能群发射率开方 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L311-L324` | group≤ceil(ng/2) 时 eps→eps^0.5（A260307 只报一次） |
| mfp_free_free | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L337-L346` | Zeldovich–Raizer p.260 公式 (5.23)/(5.24) |

```r94
# MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L339-L341
    f      = (11605 * CK_max(temp, 13.6)) ^ (7 / 2) / (z * ne^2);
    planck = 1.53e23 * f;
    ross   = 4.8e24  * f;
```

注意：L333-L334 注释写的是 `Z^2*Ni*Ne`，代码实际分母是 `z*ne^2`（即取 ni≈ne）；
温度单位 eV（×11605 转 K），下限 13.6 eV。planck/ross 是**自由程**（cm），
opa_material 里取 `1/(rho*aux.planck)` 才是不透明度（L286-L287）。

## 5. 群数控制与 NIF 的 expo

- 群数由参数 `ng` 控制、`ngflag` 控制奇偶劈裂：
  `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L86-L87`（ng=20、ngflag=1；
  灰体算例 M3D_spherical_1G_25k 为 ng=1、ngflag=0）。
- NIF 算例多一个 `expo` 参数：`MULTI-3D.2026.2/cases/M3D_NIF_MG_25k/parameters.r:L82`
  （expo=1.0），在 NIF radia.r 中 `eps = eps^expo`（MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L290、L317），对整束发射率取幂；
  spherical 版则把 sqrt 硬编码在 opa_material 的 U 分支里。

## 6. 常见错误

| 错误信息 | 原因 | 修复 |
|---|---|---|
| `nu tables differ (1)/(2)` | 混用的材料表群结构不一致 | 统一用同一 FG 群边界的表 |
| `opacity table for material X not loaded` | opamode=table 但 load_opa_table 没跑/没存进 hook | 检查初始化调用顺序 |
| `bad formatted table (1)/(2)/(3)` | 子表 lr/lt/nu 不一致或群边界不衔接 | 表文件损坏，重新生成 |

## 7. 已知陷阱 / 与文档的差异

- `W.opa.data`、`U.opa.data` 的子表 id 仍是 Au 的 SESAME 编号（`27004000 ROSSELAND M …`，
  2026-12-22 head 核实）——因为 generate_opacity_table.r 里 U/W 复用 Au() 参数结构只改
  Z/AW（L35-L44），是**已知指纹**不是表拿错。
- He/DT 没有不透明度表（opamode=`<free>`，MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L92、L106）；HDC 是 LTE 表无 EPS
  （40 个子表），eps 恒 1。
- 越界行为与 EOS 表不对称：EOS 低于下限报错，不透明度静默夹取（§3）。

## 8. 延伸阅读

- `knowledge/eos_table.md`、`knowledge/table_generation.md`、`knowledge/pitfalls.md`
- `MULTI-3D_manual_zh.pdf §8.3`（不透明度）、`§7.4.1`（群结构与合并）
- 字节级格式细节：multi-eos-format skill `knowledge/mgo_sgo_format.md`

## 9. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建 | claude |
