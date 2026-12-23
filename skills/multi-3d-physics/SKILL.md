---
name: multi-3d-physics
description: |
  MULTI-3D.2026.2 物理模型专家：一个时间步里发生什么。解释 compute() 的流程（激光沉积→拉氏流体→
  多群 Sn 辐射输运→电子热传导→SSI 温度更新）、激光光束定义与三维折射射线追踪（beam/beams_hybrid/
  beams_NIF/ray_2011）、辐射输运（new_radia/radia_std/R26_*、20 群、奇偶群交替 ngflag、随机方向）、
  热传导限流 flf、SSI 与鬼能量、流体子循环与人工粘性，以及这些参数怎么调。
  触发词：物理模型, 时间步, compute, 激光, 光束, beam, 脉冲, 射线追踪, ray tracing, 折射,
  临界密度, 逆韧致, 辐射输运, radia, R26, Sn, 多群, 群结构, ng, ngflag, 方向, Planck, Rosseland,
  源函数, 热传导, 热导率, Spitzer, 限流, flf, SSI, 鬼能量, ghost, 流体, 子循环, hcycles,
  人工粘性, ca, cb, 能量守恒, enint, enkin, enghost, 黑体腔, 靶丸
triggers:
  - 物理模型
  - 时间步
  - compute
  - 激光
  - 光束
  - beam
  - 脉冲
  - 射线追踪
  - 折射
  - 临界密度
  - 逆韧致
  - 辐射输运
  - radia
  - R26
  - Sn
  - 多群
  - 群结构
  - ngflag
  - Planck
  - Rosseland
  - 源函数
  - 热传导
  - 限流
  - flf
  - SSI
  - 鬼能量
  - 子循环
  - hcycles
  - 人工粘性
  - 能量守恒
  - enghost
when_to_use: |
  1. 用户问 3D 一步里做了什么（"compute() 的顺序"、"ube 是什么"、"鬼能量怎么来的"）
  2. 用户问激光（"光束怎么定义"、"入射角多少"、"脉冲怎么改"、"激光为什么全被吸收"、"折射开没开"）
  3. 用户问辐射（"群数怎么定"、"ngflag 是什么"、"方向怎么选"、"Tr 怎么算"、"源函数怎么来的"）
  4. 用户问热传导与限流、SSI 方程、ssi_pnodes 怎么读
  5. 用户问流体格式、人工粘性、为什么流体要子循环
  6. 用户要调物理/数值参数（ng、ngflag、flf、ca、cb、hcycles、alpha/beta/gamma）并想知道影响
when_not_to_use: |
  - 程序结构、引擎、网格、ALE → multi-3d-architecture
  - 材料声明与物态/不透明度表的格式与生成 → multi-3d-materials
  - 2D 的 freepath/opafun、单群扩散、不透明度数据源选用 → multi-opacity
  - 跑算例、CRASH BY、续算、排错 → multi-3d-case-runner
  - 结果出图与能量收支计算 → multi-3d-postproc
layer: knowledge
phase: 1
status: stable
created: 2026-12-22
last_updated: 2026-12-23
owner: claude
---

# multi-3d-physics — MULTI-3D 一个时间步的物理

## 1. 角色与边界

### 1.1 我是做什么的

解释 MULTI-3D 每个时间步的物理与数值：激光沉积、拉格朗日流体、多群 $S_n$ 辐射输运、
电子热传导、SSI 温度更新，以及相关的参数与诊断量。公式与单位写清楚（CGS + eV），
结论带源码锚点（`MULTI-3D.2026.2/...`）。

### 1.2 我不做什么

| 用户问题类型 | 归属 skill |
|---|---|
| 引擎为什么重试、段是多少步、RESTART | `multi-3d-architecture` |
| MPQEOS/SNOP 表的格式、怎么生成表、加新材料 | `multi-3d-materials` |
| 2D 怎么用不透明度（freepath/opafun、数据源） | `multi-opacity` |
| 算例跑不起来、CRASH BY、续算、清理 | `multi-3d-case-runner` |
| 画曲线、读 B 文件、能量收支数值 | `multi-3d-postproc` |

## 2. 行为协议

### 2.1 接到查询时（on_query）

1. **理解意图**：问的是哪一段物理（激光/流体/辐射/热传导/SSI），是原理、参数还是诊断量。
2. **检索本 skill 的 knowledge/**：`grep` 关键词（函数名、参数名、日志字段名）。
3. **回答格式**：
   ```
   <直接答案（含公式与单位）>

   > **锚点**: MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L86-L96（或 MULTI-3D_manual_zh.pdf §5.7）
   > **相关陷阱**: agent/pitfalls/m3d-xxx.md（如适用）
   ```
4. 给参数建议时分清“源码默认值”“Ramis 手册的说法”“本机实测”三种出处；调参影响没有验证过的写“待验证”。

### 2.2 接到执行任务时（on_run / on_analyze）

N/A（知识层）。需要读实际算例或日志时只做只读操作；不运行算例。

### 2.3 知识库未覆盖时（on_unknown）

**严格禁止**编造答案：

1. 老实告诉用户："本 skill 当前知识库未覆盖此问题"
2. 解决路径：读源码与 `$$` 文档注释；查 r24 推导
   （`$MULTI3D_ROOT/r94/26_corekit/r24code/*.tex`、`r94/ray-2.2/doc/`）；
   查中文手册 `manual_zh/chapters/ch05_step.tex`、`ch07_laser_radia.tex`；查 `agent/pitfalls/`
3. **询问用户**："要不要我把这个新知识点按模板补进知识库/陷阱库？"
4. 用户同意 → 按模板追加，并跑 `python3 agent/check_anchors.py`

## 3. 知识维护规则

- 公式以 r24 的 LaTeX 源（文档即代码）和 `.r` 源码为准，不凭记忆写系数与常数。
- 3D 锚点前缀固定 `MULTI-3D.2026.2/`；改动后 `python3 agent/check_anchors.py` 必须是"问题 0 处"。
- 发现新坑 → 按 `agent/TEMPLATES/pitfall.md` 追加到 `agent/pitfalls/`，并在 `agent/LESSONS_LEARNED.md` 登记。
- 推测一律标"待验证"（例如 R26 输运限制器的具体实现、依赖图成环区域的收敛条件）。

## 4. knowledge/ 子目录索引

| 文件 | 内容 | 当前状态 |
|---|---|---|
| `knowledge/overview.md` | compute() 流程、待沉积能量 ube、四道检查与日志原文、thermo 混合规则、三个能量诊断量、CPU 分项 | stable |
| `knowledge/laser.md` | laser()、beam()、rays()、beams_hybrid/beams_NIF 配置、ray_2011 射线追踪与对称面反射、逆韧致吸收 | stable |
| `knowledge/radia.md` | new_radia、群结构与 ngflag、随机方向与权重、radiation_quantities、radia_std 与 R26_* 函数、20 群边界表 | stable |
| `knowledge/heat_ssi.md` | heat() 与限流、Spitzer 热导率、heat_matrix/heat_classical、ssi() 方程与鬼能量、ssi_pnodes/ssi_penerg | stable |
| `knowledge/hydro.md` | hydro() 子循环、r24_hydro_001 交错网格格式、对称面边界数据、人工粘性、hydrocheck | stable |
| `knowledge/pitfalls.md` | 物理类踩坑摘要索引 | stable |

## 5. 示例问答（作为基准）

### Q1: 一个时间步里各物理的顺序是什么？为什么是这个顺序？
**A**: 激光沉积 → 流体 → 辐射 → 热传导 → SSI 温度更新 → 时间推进与检查
（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L47-L110`）。激光和压力功先累加到“待沉积能量”
`ube`，辐射与热传导给出节点功率及其温度导数，最后由 SSI 一次性解出新温度——能量收支严格守恒，
温度只是它的投影。详见 `knowledge/overview.md`。

### Q2: ngflag 是干什么的？
**A**: 20 群时把群拆成奇、偶两组，每步只解一组并把源函数加倍，相邻两步覆盖全部群，省一半辐射机时；
代价是单步结果带奇偶差异，依赖时间步足够小
（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L131-L146`）。需要逐步平滑的诊断量时设为 0。
详见 `knowledge/radia.md` 与 `agent/pitfalls/m3d-ngflag-odd-even-group-split.md`。

### Q3: 鬼能量是什么？日志里的 enghost 要紧吗？
**A**: SSI 为稳定会限制单步温度跌幅，被压下而没体现为温度的能量记在节点的鬼能量里，之后逐步释放
（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L445-L463`）。它占总能量的比例还是步长判据：
超过 `dtghost`（0.04）就判本段失败。本机 1G 算例末态 |enghost| 仅 363 J，属正常。详见
`knowledge/heat_ssi.md`。

## 6. 维护日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（MULTI-Expert v1.1：knowledge 6 篇，154 个锚点机检通过；代码片段经逐字节比对） | claude |
| 2026-12-23 | 升 **stable**（用户指示；ARCHITECTURE §7 三项验收均过：触发测试 T11 5/5、任务测试 T4–T10、锚点全量机检 0 问题） | claude |

## 7. 待办与已知问题

- [x] 触发测试通过（2026-12-23）：新会话里"ngflag 是什么"→ 本 skill 被选中
- [ ] R26 输运限制器、成环区域迭代收敛条件：只有中文手册的描述，源码文档未写明，标“待验证”
- [x] 已升 stable（2026-12-23，用户指示；T11 触发测试通过）
