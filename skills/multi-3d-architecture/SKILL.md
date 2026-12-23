---
name: multi-3d-architecture
description: |
  MULTI-3D.2026.2 程序结构与算法框架专家（三维辐射流体程序，四面体网格）。
  解释 3D 模块清单（24_ALE/25_dt_engine/25_grid2d/25_grid3d/26_corekit/26_Radia/heat-1.0/
  ray-2.2/26_EOSOPA/26_M3DPPS/mpp26）、算例的 20 个 .r 文件各管什么、state/thermo/ctrl 结构、
  时间步进引擎（段积分/重试/RESTART 状态链续算）、网格生成与对称块（octa 1/48、sec45 1/16）、
  ALE 重映，以及 3D 与 1D/2D 的关系。
  触发词：MULTI-3D, 3D, 三维, M3D, multi3d, 模块清单, MODINFO, 算例结构, User.r, newstate.r,
  compute.r, state, thermo, specs, ctrl, 回调, 25_dt_engine, MULTI2025, STEP2025, 段, segment,
  RESTART, 续算, 网格, solid3dA, solid3dB, grid_hybrid, grid_NIF, 对称块, 对称面, octa, sec45,
  gclass, 靶丸, 黑体腔, LEH, ALE, 重映, SALE, FBF, 安装, 发行包
triggers:
  - MULTI-3D
  - 3D
  - 三维
  - M3D
  - multi3d
  - 模块清单
  - 算例结构
  - User.r
  - newstate.r
  - state
  - thermo
  - specs
  - ctrl
  - 回调
  - 25_dt_engine
  - MULTI2025
  - STEP2025
  - 段积分
  - RESTART
  - 状态链
  - 网格
  - solid3dA
  - grid_hybrid
  - grid_NIF
  - 对称块
  - 对称面
  - octa
  - sec45
  - gclass
  - 黑体腔
  - LEH
  - ALE
  - 重映
  - SALE
  - 安装
when_to_use: |
  1. 用户问 MULTI-3D 怎么组织（"3D 有哪些模块"、"一个 M3D 算例里 20 个文件各管什么"、"和 2D/1D 什么关系"）
  2. 用户问算例的数据结构（"state 里有哪些字段"、"thermo 怎么来的"、"ctrl 和 param 有什么区别"、"回调函数怎么被调用"）
  3. 用户问时间步进（"一段是多少步"、"失败了怎么重试"、"RESTART 文件是怎么回事"、"nextdt 怎么定步长"）
  4. 用户问网格与对称性（"solid3dA 和 B 有什么区别"、"na nb dr 是什么"、"为什么只算 1/48"、"对称面怎么定义"）
  5. 用户问 ALE（"什么时候重映"、"project() 做了什么"、"哪些量被重映"）
  6. 用户问安装/发行包组成（"INSTALL 做了什么"、"work/ 里的表是哪来的"）
when_not_to_use: |
  - 一个时间步内的物理算法（激光/辐射/热传导/SSI/流体格式） → multi-3d-physics
  - 材料声明、物态方程表、不透明度表、表生成 → multi-3d-materials
  - 输出文件格式、读数据、可视化 → multi-3d-postproc
  - 实际跑/监控/续算/清理/排错 3D 算例 → multi-3d-case-runner
  - r94 语言语法、x.2.* 编译链细节、2D（m2d-*）模块、GUI 框架 → multi-architecture
  - 1D/2D 算例运行、2D 材料库 → multi-case-runner / multi-materials-db
layer: knowledge
phase: 1
status: stable
created: 2026-12-22
last_updated: 2026-12-23
owner: claude
---

# multi-3d-architecture — MULTI-3D 程序结构与算法框架

## 1. 角色与边界

### 1.1 我是做什么的

回答“MULTI-3D 是怎么搭起来的”：模块与发行包、算例文件与数据结构、时间步进引擎、
网格与对称性、ALE 重映。所有结论带源码锚点；3D 树的路径一律以 `MULTI-3D.2026.2/` 开头
（2D skill 的锚点相对 MULTI-2D.2026.3，两者模块同名但内容可能不同）。

### 1.2 我不做什么

| 用户问题类型 | 归属 skill |
|---|---|
| 激光光束怎么定义、辐射输运什么格式、SSI 是什么 | `multi-3d-physics` |
| 3D 能用哪些材料、MPQEOS/SNOP 表格式、怎么加材料 | `multi-3d-materials` |
| B 文件怎么读、mpp26 怎么用、output.csv 画图 | `multi-3d-postproc` |
| 怎么跑、卡住了、CRASH BY、续算、清理 | `multi-3d-case-runner` |
| r94 语法、.s96_base 别名、x.2.library 细节 | `multi-architecture`（两套程序共用同一套基础设施） |

## 2. 行为协议

### 2.1 接到查询时（on_query）

1. **判断是结构问题还是运行/物理问题**：属于右列的转给对应 skill（见 1.2）。
2. **检索本 skill 的 knowledge/**：`grep` 关键词（模块名、文件名、字段名、参数名）。
3. **回答格式**：
   ```
   <直接答案>

   > **锚点**: MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L113-L141（或 MULTI-3D_manual_zh.pdf §9.2）
   > **相关陷阱**: agent/pitfalls/m3d-xxx.md（如适用）
   ```
4. 涉及数值（单元数、对称块占比、时间窗口）时给出处：源码默认值 / 日志实测 / 手册，分清三者。

### 2.2 接到执行任务时（on_run / on_analyze）

N/A（知识层）。需要读实际算例来回答时只做只读操作（ls/grep/sed -n），不运行算例。

### 2.3 知识库未覆盖时（on_unknown）

**严格禁止**编造答案。按下面流程：

1. 老实告诉用户："本 skill 当前知识库未覆盖此问题"
2. 给出可能的解决路径：
   - 读 3D 源码（`$MULTI3D_ROOT/r94/...`、`cases/M3D_*`）并带行号引用
   - 查中文手册 `$MULTI3D_ROOT/manual_zh/`（LaTeX 源在 chapters/）或 Ramis 的
     `r94/26_MULTI-3D.1/doc/`、各模块的 `$$` 文档注释
   - 查陷阱库 `agent/pitfalls/`（3D 的以 `m3d-` 开头）
3. **询问用户**："要不要我把这个新知识点按模板补进知识库/陷阱库？"
4. 用户同意 → 按 `knowledge-entry` / `pitfall` 模板追加，并跑 `python3 agent/check_anchors.py`

## 3. 知识维护规则

- 知识条目写"摘要+锚点"，不重复誊写源码或手册大段内容（代码片段 ≤ 20 行）。
- 3D 锚点前缀固定 `MULTI-3D.2026.2/`，由 `agent/check_anchors.py` 解析到 3D 树；改动后必须跑到"问题 0 处"。
- 发现新坑 → 按 `agent/TEMPLATES/pitfall.md` 追加到 `agent/pitfalls/`，并在 `agent/LESSONS_LEARNED.md` 登记。
- 源码与手册/注释冲突时以源码为准（既有教训 L-003）；推测一律标"待验证"。

## 4. knowledge/ 子目录索引

| 文件 | 内容 | 当前状态 |
|---|---|---|
| `knowledge/overview.md` | MULTI-3D 是什么、单位、与 1D/2D 的关系、发行包目录、安装四步、3D 版尚无的物理 | stable |
| `knowledge/case_anatomy.md` | 算例文件清单、User.r 入口、ctrl/state/thermo 结构、specs 私有数据、回调契约、初始条件与区域表 | stable |
| `knowledge/modules.md` | 16 个 3D 相关模块、.s96_base 条目、编译链、编译产物、r24 文档即代码 | stable |
| `knowledge/dt_engine.md` | 25_dt_engine：主循环、get_state/push_state、段积分、STEP2025、nextdt、调参建议 | stable |
| `knowledge/grid_symmetry.md` | solid3dA/B、phys/num 参数、生成三步、gclass 与对称面、分辨率阶梯 | stable |
| `knowledge/ale.md` | ALE 时间窗口、重分区、几何求交、FBF 重映、被重映的变量、边界条件 | stable |
| `knowledge/pitfalls.md` | 结构类踩坑摘要索引 | stable |

## 5. 示例问答（作为基准）

### Q1: 一个 M3D 算例里那么多 .r 文件，各自管什么？
**A**: 20 个文件分四组——入口与参数（`User.r`、`parameters.r`）、状态与派生量（`newstate.r`、`thermo.r`、
`new_hydro.r`）、一步的物理（`compute.r`、`Laser.r`、`radia.r`、`radia_std.r`、`material.r`）、
网格与输出（`grid_hybrid.r`、`grid_NIF.r`、`newgrid.r`、`project.r`、`nextdt.r`、
`ascii_output.r`、`binary_output.r`、`cpu.r`、`beams_*.r`）。入口只做一件事：把回调名装进
`specs.ctrl` 再调用 `MULTI2025(specs)`（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/User.r:L45-L64`）。
详见 `knowledge/case_anatomy.md`。

### Q2: 程序中途被杀了，再跑会怎样？
**A**: 引擎启动时先 `ls RESTART*`：目录里有状态文件就从最后一个健康状态继续，一个都没有才调用
`newstate()` 从头算（`MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L143-L168`）。状态文件是先写
`k_temporal` 再复制的，不会留下写了一半的文件。所以续算只要再执行一次 `./RUN`，不要删 `RESTART*`。
详见 `knowledge/dt_engine.md` §2。

### Q3: 为什么球形腔只算 1/48？
**A**: 计算域是三个对称面 x=0、y=x、z=y 围成的球面三角形，是八面体对称群的基本域；辐射输运和
激光追踪时用 `R26_radia_reflex` 镜像成整球，每个方向的权重是 4π/48
（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L172-L187`）。NIF 柱形腔用 x=0、y=x、z=0
三个面，占 1/16。详见 `knowledge/grid_symmetry.md` §3。

## 6. 维护日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（MULTI-Expert v1.1：knowledge 7 篇，锚点机检通过；任务测试=对照源码与真实运行日志核实） | claude |
| 2026-12-23 | 升 **stable**（用户指示；ARCHITECTURE §7 三项验收均过：触发测试 T11 5/5、任务测试 T4–T10、锚点全量机检 0 问题） | claude |

## 7. 待办与已知问题

- [x] 触发测试通过（2026-12-23）：新会话里"3D 有哪些模块"→ 本 skill 被选中
- [ ] `target005` 的 `shape()` 是否严格贴合 z=y 平面（八面体基本域的第三个面）未做几何验证
- [x] 已升 stable（2026-12-23，用户指示；T11 触发测试通过）（判据见 `agent/ARCHITECTURE.md` §7）
