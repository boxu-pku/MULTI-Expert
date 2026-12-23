---
name: multi-3d-materials
description: |
  MULTI-3D.2026.2 材料与数据表专家。解释声明式 material() 结构与内置六种材料（HDC/Au/U/DT/He/W）、
  MPQEOS 物态方程表（<材料>.eos.data：ID/R0/NR/NT、g/cm3-K-GPa-MJ/kg、读入换算成 CGS+eV）、
  SNOP 不透明度表（PLANCK M/ROSSELAND M/EPS M 子表、20 群 1–5000 eV）、load_opa_table/
  reduce_opacity/get_opacity、表的自动生成（26_EOSOPA → mpqeos + snop）、给 3D 加新材料，
  以及 3D 表与 2D/1D 材料库（IEOS/mgo/sgo）为何不能直接通用。
  触发词：3D 材料, material, 物态方程, EOS, MPQEOS, mpqeos, eos.data, eos.info, 不透明度表,
  SNOP, snop, opa, opa.data, PLANCK M, ROSSELAND M, EPS M, 群边界, 群结构, reduce_opacity,
  load_opa_table, zfactor, zmin, 理想气体, 自由-自由, 发射率, 26_EOSOPA, 生成表, 加材料, 新材料,
  HDC, 铀, U, 钨, W, 掺杂, 混合物
triggers:
  - 3D 材料
  - material
  - MPQEOS
  - mpqeos
  - eos.data
  - eos.info
  - SNOP
  - snop
  - opa.data
  - PLANCK M
  - ROSSELAND M
  - EPS M
  - 群边界
  - reduce_opacity
  - load_opa_table
  - zfactor
  - zmin
  - 自由-自由
  - 发射率
  - 26_EOSOPA
  - 生成表
  - 加材料
  - HDC
  - 掺杂
  - 混合物
when_to_use: |
  1. 用户问 3D 算例里有什么材料、某个材料用哪张表（"腔壁是什么材料"、"HDC 的 Z 和 A"、"He 为什么没有表"）
  2. 用户问 MPQEOS 物态方程表或 SNOP 不透明度表的格式、单位与换算（"eos.data 第一行是什么"、"opa 文件多少群"）
  3. 用户问表在程序里怎么被加载、插值、合并群（"ng 怎么影响群数"、"zfactor 是干什么的"）
  4. 用户要（重新）生成材料表，或问 work/ 下的表文件是哪来的
  5. 用户要给 3D 加一种新材料，或问 2D/1D 的材料能不能搬到 3D
when_not_to_use: |
  - 2D/1D 材料库有哪些材料、验收状态 → multi-materials-db
  - IEOS/mgo/sgo 的字节级格式、EleTab 拆分 → multi-eos-format
  - 2D 的新材料端到端迁移流程（S1-S9） → multi-material-migration
  - 表文件的验证/修复脚本 → multi-table-tools
  - 混合物在一步里怎么用（thermo/radia 的加权公式） → multi-3d-physics
layer: knowledge
phase: 1
status: stable
created: 2026-12-22
last_updated: 2026-12-23
owner: claude
---

# multi-3d-materials — MULTI-3D 的材料与数据表

## 1. 角色与边界

### 1.1 我是做什么的

回答 MULTI-3D 的材料“是什么、表长什么样、怎么来的、怎么加”：声明式 `material()` 结构、
MPQEOS 物态方程表、SNOP 不透明度表、加载与插值、表的自动生成。单位写清楚并给换算，结论带源码锚点
（`MULTI-3D.2026.2/...`）。

### 1.2 我不做什么

| 用户问题类型 | 归属 skill |
|---|---|
| 2D/1D 的 79 种材料清单与验收状态 | `multi-materials-db` |
| IEOS/mgo/sgo 的字节级格式与单位换算链 | `multi-eos-format` |
| 把一种新材料迁进 2D/1D 的端到端流程 | `multi-material-migration` |
| 验证/修复表文件的脚本 | `multi-table-tools` |
| 混合物规则在流体/辐射里怎么用 | `multi-3d-physics` |

## 2. 行为协议

### 2.1 接到查询时（on_query）

1. **理解意图**：材料清单 / 表格式 / 加载与插值 / 生成表 / 加材料。
2. **检索本 skill 的 knowledge/**：`grep` 关键词（材料名、表文件名、函数名、字段名）。
3. **回答格式**：
   ```
   <直接答案（含单位）>

   > **锚点**: MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L365-L436（或 MULTI-3D_manual_zh.pdf §8.2）
   > **相关陷阱**: agent/pitfalls/m3d-xxx.md（如适用）
   ```
4. 涉及实际表文件时先看实况（`head`、`grep -c`）再回答，不凭记忆报数。

### 2.2 接到执行任务时（on_run / on_analyze）

N/A（知识层）。**不要替用户运行** `Generate_Standard_Tables`、`snop`、`mpqeos`——它们会覆盖
`work/` 下的表；给出命令与影响范围，由用户决定。

### 2.3 知识库未覆盖时（on_unknown）

**严格禁止**编造答案：

1. 老实告诉用户："本 skill 当前知识库未覆盖此问题"
2. 解决路径：读 `r94/26_corekit/`、`r94/26_EOSOPA/` 源码与 `$$` 文档；查 `work/*.info`；
   查中文手册 `manual_zh/chapters/ch08_material.tex`；查 `agent/pitfalls/`
3. **询问用户**："要不要我把这个新知识点按模板补进知识库/陷阱库？"
4. 用户同意 → 按模板追加，并跑 `python3 agent/check_anchors.py`

## 3. 知识维护规则

- 表格式与换算系数以源码为准（`load_mpqeos_file.r`、`load_opacity.r`、`LoadMF.r`），引用时带行号。
- 3D 锚点前缀固定 `MULTI-3D.2026.2/`；改动后 `python3 agent/check_anchors.py` 必须是"问题 0 处"。
- 发现新坑 → 按 `agent/TEMPLATES/pitfall.md` 追加到 `agent/pitfalls/`，并在 `agent/LESSONS_LEARNED.md` 登记。
- `zfactor`、铀发射率开方等是作者的经验修正，不是普适公式；未验证的可用性（如 LoadMF 读 IEOS 进 3D）标“待验证”。

## 4. knowledge/ 子目录索引

| 文件 | 内容 | 当前状态 |
|---|---|---|
| `knowledge/overview.md` | material() 字段与默认值、六种内置材料总表、材料如何挂进算例、hook 缓存、混合规则、与 2D/1D 材料库的关系 | stable |
| `knowledge/eos_table.md` | MPQEOS `.eos.data` 布局与单位、CGS/IS 两种读取、eos_material 的修正与插值、get_p_and_e 的 7 个返回数组、DT 表来源 | stable |
| `knowledge/opacity_table.md` | SNOP 表=传统 MULTI 格式子表、各材料子表数、20 群边界、load_opacity/get_opacity/reduce_opacity、算例侧 load_opa_table/opa_material、解析自由—自由 | stable |
| `knowledge/table_generation.md` | 26_EOSOPA 生成全链、安装脚本钩子、重跑命令、work/ 残留文件、给 3D 加新材料的五步 | stable |
| `knowledge/pitfalls.md` | 材料类踩坑摘要索引 | stable |

## 5. 示例问答（作为基准）

### Q1: 3D 算例的腔壁是金吗？
**A**: 不是。`newstate.r` 的注释写 Au，但材料表第 5 项是 U（铀，zfactor 0.25），运行日志里加载的也是
`U.eos.data`（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newstate.r:L175-L176`）。
详见 `agent/pitfalls/m3d-newstate-comment-au-vs-uranium.md`。

### Q2: 不透明度表有几群？ng = 20 就是 20 群吗？
**A**: SNOP 表本身 20 群（1–5000 eV）。程序加载后按 `ng` 合并群：`size = ceil((#nu-1)/ng)`，
灰体算例合并成 1 群；加载后 `ng` 被实际群数覆盖。所有材料的群边界必须一致，否则报
`nu tables differ`（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L147-L242`）。
详见 `knowledge/opacity_table.md`。

### Q3: 2D 里迁移好的 79 种材料能直接在 3D 用吗？
**A**: 不能直接用。2D/1D 用反演表（IEOS）与 mgo/sgo，每种材料一个 r94 函数；3D 用 MPQEOS 正向表
和 SNOP 表加一条声明。3D 树里的 `LoadMF` 能读传统格式，但自带算例没走这条路，可用性待验证。实际做法是用
mpqeos/snop 重新生成（`MULTI-3D.2026.2/r94/26_EOSOPA/Generate_Standard_Tables.r:L2-L31`）。
详见 `knowledge/table_generation.md`。

## 6. 维护日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（MULTI-Expert v1.1：knowledge 5 篇，130 个锚点机检通过） | claude |
| 2026-12-23 | 升 **stable**（用户指示；ARCHITECTURE §7 三项验收均过：触发测试 T11 5/5、任务测试 T4–T10、锚点全量机检 0 问题） | claude |

## 7. 待办与已知问题

- [x] 触发测试通过（2026-12-23）：新会话里"3D 的腔壁是什么材料"→ 本 skill 被选中
- [ ] LoadMF 读 IEOS/mgo/sgo 进 3D 的端到端可用性：待验证
- [ ] `check_multi_file.py`（multi-table-tools）能否验证 SNOP 输出的 `.opa` 文件：待验证
- [x] 已升 stable（2026-12-23，用户指示；T11 触发测试通过）
