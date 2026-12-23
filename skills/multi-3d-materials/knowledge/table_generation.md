---
title: 表的生成与重跑 — 26_EOSOPA 流程、安装钩子与给 3D 加新材料
skill: multi-3d-materials
category: recipes
source_anchors:
  - MULTI-3D.2026.2/r94/26_EOSOPA/Generate_Standard_Tables.r:L31-L42
  - MULTI-3D.2026.2/r94/26_EOSOPA/generate_eos_table.r:L23-L49
  - MULTI-3D.2026.2/r94/26_EOSOPA/run_mpqeos.r:L100-L138
  - MULTI-3D.2026.2/r94/26_EOSOPA/generate_DT_table.r:L107-L115
  - MULTI-3D.2026.2/r94/26_EOSOPA/generate_opacity_table.r:L50-L113
  - MULTI-3D.2026.2/r94/26_MULTI-3D.1/scripts/install_MULTI-3D.2026.2.sh:L224-L230
  - MULTI-3D_manual_zh.pdf §8.4
doc_ref: "MULTI-3D_manual_zh.pdf §8.4, §8.5"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 26_EOSOPA
  - MPQEOS
  - SNOP
  - 生成表
  - 新材料
  - 安装
---

# 表的生成与重跑：26_EOSOPA

> **TL;DR**：`Generate_Standard_Tables`（安装在 `$MULTI/work/` 下）一键生成 Au/HDC/U/W 的 EOS+不透明度表和 DT 的 EOS 表：EOS 走 run_mpqeos（写 dummy.PAR→mpqeos→dummy.301 改名），不透明度走 SNOP（写 SNOP.INPUT→snop→SNOP.TAB/SNOP.INHALT 改名）。加新材料 = 生成两张表 + material() 加分支 + 挂进 state.mat，无需重编译。

## 1. 原理 / 设计动机

3D 算例只消费 `$MULTI/work/` 下的表文件；把"算表"独立成 `r94/26_EOSOPA` 模块，安装脚本最后
一步自动跑一遍（有 `Au.eos.data` 就跳过），算例因此保持纯数据声明式。要重算或加新材料时
在 work/ 里重跑同一入口即可。

## 2. 入口与子程序

### 2.1 关键位置

| 功能 | 锚点 | 说明 |
|---|---|---|
| 总入口 | `MULTI-3D.2026.2/r94/26_EOSOPA/Generate_Standard_Tables.r:L31-L42` | 依次 generate_eos_table×4 + generate_DT_table + generate_opacity_table×4 |
| 材料参数 | `MULTI-3D.2026.2/r94/26_EOSOPA/generate_eos_table.r:L23-L49` | ρ0/Z/A/体模量：Au 19.2/162 GPa、U 19.05/100、HDC 3.51535/442.3、W 19.25/310 |
| 网格分辨率 | `MULTI-3D.2026.2/r94/26_EOSOPA/generate_eos_table.r:L61-L62` | tratio、rratio 各 13 元素；得到 49×29 网格 |
| 写 .eos.info | `MULTI-3D.2026.2/r94/26_EOSOPA/generate_eos_table.r:L68-L72` | 四行纯文本 |
| MPQEOS 调用 | `MULTI-3D.2026.2/r94/26_EOSOPA/run_mpqeos.r:L100-L138` | dummy.PAR（L122）→`mpqeos dummy`（L129）→`cp dummy.301 <材料>.eos.data`（L137） |
| DT 表转换 | `MULTI-3D.2026.2/r94/26_EOSOPA/generate_DT_table.r:L107-L115` | 单位换算 ×100、z≡1、组装 `0:0:NR:NT:…` |
| SNOP 调用 | `MULTI-3D.2026.2/r94/26_EOSOPA/generate_opacity_table.r:L50-L113` | 写 SNOP.INPUT（L51）→`snop`（L78）→SNOP.TAB→.opa、SNOP.INHALT→.info（L108-L112） |
| SNOP 参数结构 | `MULTI-3D.2026.2/r94/26_EOSOPA/generate_opacity_table.r:L119`（HDC）、`L288`（Au） | U/W 复用 Au() 只改 Z/AW（L35-L44） |
| 安装钩子 | `MULTI-3D.2026.2/r94/26_MULTI-3D.1/scripts/install_MULTI-3D.2026.2.sh:L224-L230` | `if [ ! -f $MULTI/work/Au.eos.data ]` 才 `x.2.build` 并执行 |

### 2.2 入口片段

```r94
# MULTI-3D.2026.2/r94/26_EOSOPA/Generate_Standard_Tables.r:L31-L42
entry Generate_Standard_Tables()
{
    generate_eos_table("Au");
    generate_eos_table("HDC");
    generate_eos_table("U");
    generate_eos_table("W");
    generate_DT_table();
    generate_opacity_table("Au");
    generate_opacity_table("HDC");
    generate_opacity_table("U");
    generate_opacity_table("W");
}
```

LTE/非 LTE 由结构体成员 EQ 决定：HDC `EQ=0`（LTE，L204）、Au `EQ=1`（非 LTE，L373）——
这正是不透明度子表 40 个与 60 个的差别（见 opacity_table.md §2）。

## 3. 重跑命令与残留文件

```bash
cd $MULTI3D_ROOT/work && ./Generate_Standard_Tables   # 覆盖 *.eos.data / *.opa
```

- 安装脚本只在没有 `Au.eos.data` 时才生成；改了表想重装得先删旧表或直接如上重跑。
- `work/` 里的 `dummy.301`、`dummy.304`、`dummy.305`、`dummy.CST`、`dummy.PAR`、`SNOP.INPUT`
  是 MPQEOS/SNOP 的输入输出残留（2026-12-22 ls 实况），可删，下次生成自动重建
  （manual_zh §8.4 warnbox 同口径）。SNOP.INPUT 是**最后一次**生成（W）的参数快照。

## 4. 给 3D 加一种新材料 X（逐步）

1. **EOS 表**：在 `generate_eos_table.r` 照 Au 分支加 X 的 ρ0/Z/A/体模量
   （模式见 `MULTI-3D.2026.2/r94/26_EOSOPA/generate_eos_table.r:L23-L49`；或直接调 `run_mpqeos(rho0,z,a,bulk,rratio,tratio,"X.eos.data")`，
   签名在 `MULTI-3D.2026.2/r94/26_EOSOPA/run_mpqeos.r:L2-L16`），并让 `MULTI-3D.2026.2/r94/26_EOSOPA/Generate_Standard_Tables.r:L31-L42` 调用它；
   `.eos.info` 可仿 `MULTI-3D.2026.2/r94/26_EOSOPA/generate_eos_table.r:L68-L72` 生成。
2. **不透明度表**：在 `generate_opacity_table.r` 复制 HDC()/Au() 参数结构改 Z/AW/群边界
   （结构在 `MULTI-3D.2026.2/r94/26_EOSOPA/generate_opacity_table.r:L119`、`L288`；U/W 的改法示例 L35-L44），
   在 L87-L106 的改名映射里加 `X.opa`/`X.info` 分支。LTE 材料设 `EQ=0`。
3. **算例声明**：在算例 `material.r` 加分支（模式 `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L40-L53`）：
   `m.key=<X>`、表文件名、`zfactor=1`、`zmin=1`、`z`、`a`；未知名字会报
   `unknown material`（L129-L131）。注意每个算例目录有自己的一份 material.r。
4. **挂进状态**：`newstate.r` 的 `state.mat` 加 `material("X")`，`state.mass` 加对应分质量项
   （`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newstate.r:L175-L178`）；材料总数 ≤8
   （`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L119-L120`）。
5. **确认**：output 里应出现 `loaded table X.eos.data`（MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L381-L382）与
   `loaded table X.opa`（L182-L183），且群边界与其它材料一致（L208-L219，否则
   `nu tables differ`）。

与 2D 迁移流程（multi-material-migration：拆总 IEOS、格式验证、写 Material.r 函数并重编译、
建 1D 验收算例）的本质区别：3D 不搬旧表而是**重新正向生成** MPQEOS/SNOP 表，材料声明是纯
数据分支，不涉及 r94 重编译；2D 反演表要进 3D 仍需自行转换（overview.md §7，待验证路径）。

## 5. 与其他部分的耦合

| 方向 | 关联部分 | 关系 |
|---|---|---|
| 上游 | `r94/mpqeos-0.3`、`r94/snop-0.2` | 被调用的生成器（run_mpqeos 会自动 make） |
| 下游 | `cases/*/material.r` | 按文件名消费 work/ 表 |
| 安装 | `MULTI-3D.2026.2/r94/26_MULTI-3D.1/scripts/install_MULTI-3D.2026.2.sh:L224-L230` | 缺 Au.eos.data 时自动触发生成 |
| 诊断 | `knowledge/eos_table.md`、`opacity_table.md` | 表格式与读入换算 |

## 6. 常见错误

| 错误信息 | 原因 | 修复 |
|---|---|---|
| `unknown material "X"` (generate_eos_table) | 只加了 opacity 没加 EOS 分支（或反之） | 两侧都加 |
| `executable 'snop' not available` 循环 | snop 未编译 | MULTI-3D.2026.2/r94/26_EOSOPA/generate_opacity_table.r:L57-L68 会自动 make+x.2.build |
| 表改了但算例没变化 | 安装钩子有 Au.eos.data 即跳过 | work/ 下手动重跑 Generate_Standard_Tables |

## 7. 已知陷阱 / 与文档的差异

- dummy.PAR 里 TF-Table 路径指向 `tabelle/tabelle1197`（MULTI-3D.2026.2/r94/26_EOSOPA/run_mpqeos.r:L102），MPQEOS 数据
  依赖 mpqeos-0.3 的 `tabelle/` 目录——移动树时别丢。
- NPLA/NROSS 等 SESAME 表编号"currently not used"（MULTI-3D.2026.2/r94/26_EOSOPA/generate_opacity_table.r:L251 注释），
  U/W 表保留 Au 编号 2700xxxx 即由此来。

## 8. 延伸阅读

- `knowledge/eos_table.md`（.eos.data 格式）、`knowledge/opacity_table.md`（.opa 格式）
- `MULTI-3D_manual_zh.pdf §8.4`（自动生成）、`§8.5`（添加新材料）、`§15.2`
- SNOP 输入卡全解：`r94/snop-0.2/SNOP.MANUAL` §2

## 9. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建 | claude |
