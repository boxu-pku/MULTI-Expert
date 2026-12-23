---
title: MULTI-3D 材料模型总览 — material() 声明式结构、六种内置材料与表文件
skill: multi-3d-materials
category: overview
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L14-L134
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L443-L484
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newstate.r:L175-L178
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L119-L120
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/thermo.r:L63-L88
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L304-L315
  - MULTI-3D.2026.2/r94/26_corekit/LoadMF.r:L1-L54
  - MULTI-3D_manual_zh.pdf §8.1
doc_ref: "MULTI-3D_manual_zh.pdf §8.1"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - material
  - 材料定义
  - newstate
  - hook
  - 混合物
  - 2D对比
---

# MULTI-3D 材料模型总览

> **TL;DR**：3D 材料模型 = 声明式 `material(name)` 结构 + 两种表（MPQEOS 物态方程、SNOP 不透明度）。内置 HDC/Au/U/DT/He/W 六种，表文件在 `$MULTI/work/`；算例经 `state.mat` 列表（最多 8 种）挂进状态，混合物按质量加权。2D 材料表不能直接搬进 3D。

## 1. 原理 / 设计动机

与 2D"每种材料一个 r94 函数 + 六表"不同，MULTI-3D 把材料做成**纯数据**：一个 `material(name)`
函数按名字返回一个 struct，字段声明该材料用哪张 EOS 表（或理想气体）、哪张不透明度表（或解析
自由—自由）、电离度修正等；表本体放在 `$MULTI/work/` 下由 `26_EOSOPA` 生成（见
`table_generation.md`）。运行期表格缓存进 `hook()` 公共存储，按材料 key 索引、每个表只加载一次。
单位约定为 CGS + eV（表读入时换算，见 `eos_table.md` §2）。

## 2. 源码实际实现 / 权威定义

### 2.1 关键位置

| 功能 | 锚点 | 说明 |
|---|---|---|
| material() 全函数 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L14-L134` | 每个算例目录自带一份 material.r（10 个 M3D 算例内容相同） |
| 字段与默认值 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L21-L34` | 仅 gamma 有默认值 5/3，其余为 `*` 由分支赋值 |
| 六个材料分支 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L40-L123` | HDC/Au/U/DT/He/W 各 14 行 |
| 未知材料报错 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L129-L131` | `error("unknown material ":name)` |
| 挂进算例 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newstate.r:L175-L178` | `state.mat` 结构列表 + `state.mass` 分密度数组 |
| 材料数上限 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L119-L120` | `if(nmat > 8)error("too many materials")` |
| hook() 公共存储 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L443-L484` | 以材料 key（`<HDC>` 等常量）为索引缓存 eos/opa 表 |
| 热力学混合 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/thermo.r:L63-L88` | P、e、cv、c² 按质量加权；ne 求和；zeff=Σz·nᵢ/ne |
| 不透明度混合 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L304-L315` | Planck/Rosseland 质量加权，eps=Σm·κ·ε/mc/κ |

### 2.2 核心片段：字段声明

```r94
# MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L21-L34
    m = struct();
    struct(m, <name>,    *);    $-- name of the material
    struct(m, <key>,     *);    $-- key for the material
    struct(m, <eosmode>, *);    $-- <table> or <ideal>
    struct(m, <eostab>,  *);    $-- name of the MPQEOS table
    struct(m, <eosinfo>, *);    $-- name of file with information (opt)
    struct(m, <opamode>, *);    $-- <table> or <free>
    struct(m, <opatab>,  *);    $-- name of the SNOP table
    struct(m, <opainfo>, *);    $-- name of file with information (opt)
    struct(m, <zfactor>, *);    $-- z multiplier
    struct(m, <zmin>,    *);    $-- minimum ionization
    struct(m, <z>,       *);    $-- atomic number
    struct(m, <a>,       *);    $-- atomic mass
    struct(m, <gamma>,   5/3);  $-- 5/3 for a plasma
```

## 3. 要点速查：六种内置材料

| 材料 | EOS | 不透明度 | zfactor | Z | A | 表文件（`$MULTI/work/`） |
|---|---|---|---|---|---|---|
| HDC | 表 `HDC.eos.data` | 表 `HDC.opa`（LTE，无 EPS） | 1 | 6 | 12 | HDC.eos.data/.eos.info/.opa/.info |
| Au | 表 `Au.eos.data` | 表 `Au.opa`（非 LTE，含 EPS） | 0.5 | 79 | 196.97 | Au.eos.data/.eos.info/.opa/.info |
| U | 表 `U.eos.data` | 表 `U.opa.data`（非 LTE） | 0.25 | 92 | 238.035 | U.eos.data/.eos.info/.opa.data/.opa.info |
| DT | 表 `DT.eos.data`（非 MPQEOS，反演表转换） | 解析 free-free | 1 | 1 | 2.5 | DT.eos.data/.eos.info |
| He | 理想气体 | 解析 free-free | `*` | 2 | 4 | 无 |
| W | 表 `W.eos.data` | 表 `W.opa.data` | 1 | 74 | 183.84 | W.eos.data/.eos.info/.opa.data/.opa.info |

- 分支行号：HDC `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L40-L53`、Au L54-L67、U L68-L81、DT L82-L95、He L96-L109、W L110-L123。
- **Au 已定义但 10 个 M3D 算例都没用**：腔壁是 U（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newstate.r:L175-L176` 的 state.mat 为
  `[DT, HDC, He, U, W]`；L120-L126 区域注释仍写 "hohlraum walls (Au)"，是陈旧注释）。
- `work/` 表文件实况（2026-12-22 ls）：Au/HDC/U/W/DT 的 `*.eos.data`+`*.eos.info`，
  Au/HDC 的 `.opa`+`.info`，U/W 的 `.opa.data`+`.opa.info`，另有 dummy.* 残留与 SNOP.INPUT。

## 4. 典型用法

```r94
# MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newstate.r:L175-L178
   state.mat   = [material("DT"), material("HDC"),
                  material("He"), material("U"), material("W")];
   vol         = double(CK_vol(solid3d.cn, solid3d.r));
   state.mass  = [(rho1+rho2)*vol, rho3*vol, rho4*vol, rho5*vol, rho6*vol];
```

`state.mat` 列表顺序与 `state.mass` 分质量数组一一对应；`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L119-L120` 强制最多 8 种。

## 5. 与其他部分的耦合

| 方向 | 关联部分 | 关系 |
|---|---|---|
| 上游 | `r94/26_EOSOPA/Generate_Standard_Tables.r` | 生成 work/ 下全部标准表 |
| 下游 | `thermo.r`、`radia.r` | 逐材料调 `eos_material` / `opa_material` 后按质量加权混合 |
| 存储 | `material.r` 的 `hook()`（L443-L484） | eos/opa 表只加载一次，按 `<HDC>` 等 key 缓存 |
| 2D | MULTI-2D 材料库（79 种，IEOS/mgo/sgo） | 格式不同，不能直接搬；见 §7 |

## 6. 常见错误

| 错误信息 | 原因 | 修复 |
|---|---|---|
| `unknown material X` | material() 没有该名字的分支 | 在算例 material.r 加分支（见 `table_generation.md` §4） |
| `too many materials` | state.mat 超过 8 种 | 合并材料（上限在 MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L119-L120） |
| `opacity table for material X not loaded` | 用表前没调 load_opa_table | 检查初始化顺序 |

## 7. 已知陷阱 / 与文档的差异

- newstate.r 区域注释（L120-L126）说腔壁是 Au，实际 state.mat 用 U：详见
  `agent/pitfalls/m3d-newstate-comment-au-vs-uranium.md`。
- **2D 材料不能直接搬进 3D**：2D 用反演 IEOS 表（ρ(T,e)，Mbar 单位）与 mgo/sgo 不透明度表；
  3D 用 MPQEOS 正向表与 SNOP 表。`MULTI-3D.2026.2/r94/26_corekit/LoadMF.r:L1-L54` 能读传统 MULTI 格式
  （mgo/sgo/ieos 三类，注释注明是 `matter-3.1/Mat2013_LoadMF.r` 的拷贝），但在 3D 树里只被
  `MULTI-3D.2026.2/r94/26_corekit/load_opacity.r:L195` 调用（读 SNOP 子表），没有任何算例用它加载 IEOS/mgo/sgo 材料表——
  能否借它端到端迁移 2D 材料**待验证**。手册 §8.5 末尾 notebox 与 §15.2 表格同此口径。

## 8. 延伸阅读

- `knowledge/eos_table.md`（MPQEOS 表格式与换算）、`knowledge/opacity_table.md`（SNOP 表）
- `knowledge/table_generation.md`（26_EOSOPA 生成流程与加新材料步骤）
- `MULTI-3D_manual_zh.pdf §8.1`（材料结构）、`§15.2`（26_corekit 函数一览）
- 2D 侧对照：multi-eos-format、multi-materials-db skill

## 9. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建 | claude |
