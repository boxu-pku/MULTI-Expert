---
title: MPQEOS 物态方程表 .eos.data — 格式、单位换算与 eos_material 求值
skill: multi-3d-materials
category: reference
source_anchors:
  - MULTI-3D.2026.2/r94/26_EOSOPA/run_mpqeos.r:L18-L38
  - MULTI-3D.2026.2/r94/26_corekit/load_mpqeos_file.r:L20-L34
  - MULTI-3D.2026.2/r94/26_corekit/load_mpqeos_file.r:L54-L78
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L365-L436
  - MULTI-3D.2026.2/r94/26_corekit/get_p_and_e.r:L60-L98
  - MULTI-3D.2026.2/r94/26_corekit/get_p_and_e.r:L325-L352
  - MULTI-3D.2026.2/r94/26_EOSOPA/generate_DT_table.r:L2-L9
  - MULTI-3D_manual_zh.pdf §8.2
doc_ref: "MULTI-3D_manual_zh.pdf §8.2"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - MPQEOS
  - eos表
  - 单位换算
  - 双线性插值
  - 理想气体
  - DT表
---

# MPQEOS 物态方程表 .eos.data

> **TL;DR**：`.eos.data` 是纯 ASCII 的 SESAME 型规则网格表：首行 ID/ρ0/NR/NT，随后 R(g/cm³)、T(K)、P(GPa)、E(MJ/kg)、Z。`load_mpqeos_file_CGS` 读入并换算成 CGS+eV；`eos_material` 首次加载时修正 z 表首行并乘 zfactor，再经 `get_p_and_e` 双线性插值返回 7 个数组。DT 表不是 MPQEOS 算的。

## 1. 原理 / 设计动机

MULTI-3D 不像 2D 那样读反演 IEOS 表，而是用 MPQEOS（`r94/mpqeos-0.3`，见 manual_zh ch15 §15.2）
正向算出 P(ρ,T)、e(ρ,T)、Z(ρ,T)。文件格式沿用 SESAME 逻辑结构，格式权威描述在
`run_mpqeos.r` 的 `$$` 文档（`MULTI-3D.2026.2/r94/26_EOSOPA/run_mpqeos.r:L18-L38`）：
纯 ASCII 数字，空格/换行分隔，每行约 64 字符 4 个数；数据按温度主序（同一温度下密度递增）排列。

## 2. 文件格式与单位

| 段 | 个数 | 原始单位（文件内） | 读入后（CGS+eV） |
|---|---|---|---|
| ID | 1 | 无用（MPQEOS 表恒为 1111；DT 表为 0） | 不读 |
| R0 | 1 | g/cm³ 正常密度 | 不用 |
| NR、NT | 2 | 网格点数 | — |
| R[NR] | NR | g/cm³ | g/cm³（÷1000 后再×1000，净不变） |
| T[NT] | NT | **K** | eV（÷11604.51812） |
| P[NR×NT] | NR×NT | GPa | dyn/cm²（×10） |
| E[NR×NT] | NR×NT | MJ/kg | erg/g = cm²/s²（×10000） |
| Z[NR×NT] | NR×NT | 电离度 | 原样 |

本机实况（2026-12-22 `head -c 300`）：`Au.eos.data` 首行 `1111  1.92000000e+01  4.90000000e+01
 2.90000000e+01`（ID=1111、R0=19.2、NR=49、NT=29）；`DT.eos.data` 首行 `0 0 50 23`（ID=0、R0=0、
NR=50、NT=23）；`HDC.eos.data` 首行 `1111 3.51535 49 29`。

`.eos.info` 是纯文本说明（generate_eos_table.r 生成），如 `Au.eos.info`：
`rho = 19.2 g/cm3 / z = 79 / a = 196.967 / bulk = 162 Gpa`；`DT.eos.info` 末行注明
`table generated from [mat_DT-1.0]/DT_EOS`。加载日志会把它逐行回显（MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L384-L390）。

## 3. 读取与换算（源码数字）

`load_mpqeos_file_IS`（文档 L36-L53、实现 L54-L78）按 `nr=data[3]`、`nt=data[4]` 切分并转 IS 单位；
`load_mpqeos_file_CGS` 再换算：

```r94
# MULTI-3D.2026.2/r94/26_corekit/load_mpqeos_file.r:L20-L34
load_mpqeos_file_CGS(file)
{
    table = copy(table);
$ - load table in IS
    table = load_mpqeos_file_IS(file);
$ - convert densities from Kg/m^3 to g/cm^3
    table.r = table.r / 1000;
$ - convert temperatures from K to eV
    table.t = table.t / 11604.51812;
$ - convert pressures from (Kg m/s^2)/m^2 to (g cm/s^2)/cm
    table.p = table.p * 10;
$ - convert specific energies from m^2/s^2 to cm^2/s^2
    table.e = table.e * 10000;
    return(table);
}
```

换算系数以源码为准：密度 ÷1000、温度 ÷**11604.51812**、压力 ×10、能量 ×10000。
文件总长校验 `n = 4+nr+nt+3*nr*nt`，不符报 `file format error 2`（L60-L64）。

## 4. 求值路径 eos_material

关键位置（均在 `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r`）：

| 步骤 | 锚点 | 说明 |
|---|---|---|
| 首次加载并报告 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L378-L391` | `loaded table X.eos.data` + zfactor + info 回显 |
| z 表首行修正 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L392-L400` | "correct mistake in MPQEOS z-tables"：用第二密度值覆盖第一密度行 |
| zfactor | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L406` | `tab.z = tab.z * m.zfactor`（Au 0.5、U 0.25，见 pitfalls.md） |
| 插值 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L413` | `eos = get_p_and_e(tables.eos, rho, temp)` |
| zmin | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L419-L420` | `z[pos(z<1)] = 1` |
| 理想气体分支 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L428` | `ideal_p_and_e(m.z, m.a, m.gamma, rho, temp)` |

`get_p_and_e`（`MULTI-3D.2026.2/r94/26_corekit/get_p_and_e.r:L60-L98`）返回 7 个数组：
`[P, ∂P/∂ρ, ∂P/∂T, e, ∂e/∂ρ, ∂e/∂T, Z]`，单位与传入 table 相同（CGS+eV）。
理想气体 `ideal_p_and_e`（L21-L53，CGS：amu=1.6726e-24 g、kB=1.6022e-12 erg/eV）返回同构 7 数组；
声速平方 `sound_speed`（L1-L20）：`c2 = dpdr + dpdt/dedt*(p/rho^2 - dedr)`。

**越界行为**（以 get_p_and_e.r 的 C 例程 find 为准，L325-L352）：密度/温度低于表下限 →
`DError("find: x<a[0]")` 报错；高于上限 → 2026-03-03 修改后不再报错，**返回最后一段做外推**
（L334-L339 注释 "allow extrapolation instead of error"）。不透明度表的越界处理不同（见
opacity_table.md）。

## 5. DT 表的特殊性

DT 的 `.eos.data` **不是 MPQEOS 输出**：`generate_DT_table`
（`MULTI-3D.2026.2/r94/26_EOSOPA/generate_DT_table.r:L2-L9`）从 2D 反演表
`mat_DT-1.0/DT_EOS` 插值转换，单位对齐 MPQEOS（L100-L108：Mbar→GPa ×100、
Mbar·cm³/g→MJ/kg ×100），电离度**恒置 1**（L109），组装时 ID=0、R0=0（L115）。
所以 DT 表首行四个数是 `0 0 50 23` 而非 `1111 ρ0 …`。

## 6. 典型用法（诊断命令）

```bash
head -c 300 $MULTI3D_ROOT/work/Au.eos.data   # 看首行 ID/R0/NR/NT
cat $MULTI3D_ROOT/work/Au.eos.info           # 纯文本说明
wc -w  $MULTI3D_ROOT/work/Au.eos.data        # 总数应 = 4+49+29+3*49*29
```

## 7. 已知陷阱 / 与文档的差异

- MPQEOS z 表首行本身有错，读入时强制用第二行覆盖（MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L392-L400）——别把首行 z 当数据用。
- zfactor 是经验修正，换材料/换表时必须复核（见 `knowledge/pitfalls.md`）。
- `ideal_p_and_e` 的 `$$` 注释把 rho 写成 (g/cm^2)（MULTI-3D.2026.2/r94/26_corekit/get_p_and_e.r:L28），是笔误，实为 g/cm³。

## 8. 延伸阅读

- `knowledge/table_generation.md`（表怎么生成）、`knowledge/pitfalls.md`（zfactor 等陷阱）
- `MULTI-3D_manual_zh.pdf §8.2.1`（MPQEOS 表）、`§8.2.2`（eos_material）、`§15.2`（corekit 函数表）
- 格式原始出处：2D 手册 2009-multi2d.pdf p.35（MULTI-3D.2026.2/r94/26_EOSOPA/run_mpqeos.r:L18-L19 注释所指）

## 9. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建 | claude |
