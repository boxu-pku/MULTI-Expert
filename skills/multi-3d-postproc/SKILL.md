---
name: multi-3d-postproc
description: |
  MULTI-3D.2026.2 结果后处理专家（工具层）。解释一次 3D 运行的全部输出文件（output、output.csv、
  B<时间>、<时间>.d、static_cn、solid3d、RESTART、INFO.summary、cputime）、r94A 二进制格式的读法、
  GUI 后处理（mpp26_22 + rgl4view + Table + scanoutput）的操作流程、26_M3DPPS 工具，
  并用附带的 tools/r94io.py、make_figs.py 不靠 GUI 读三维场、画径向分布、镜像成整靶、算能量收支，
  用 tools/plot_3d_history.py 一条龙出 PRL 风格的能量/激光功率历史曲线图。
  触发词：3D 后处理, 3D 结果, 可视化, B文件, B<时间>, r94A, 二进制, static_cn, output.csv,
  scanoutput, mpp26, mpp26_22, rgl4view, Table, M3DPPS, core_evolution, symmetry_analysis,
  r94io, 读数据, 径向分布, 镜像, 八面体, INFO.summary, 能量收支, plot2d, 3D 看图, 出图,
  历史曲线, 激光功率曲线, plot_3d_history
triggers:
  - 3D 后处理
  - 3D 结果
  - B文件
  - r94A
  - static_cn
  - output.csv
  - scanoutput
  - mpp26
  - mpp26_22
  - rgl4view
  - M3DPPS
  - core_evolution
  - symmetry_analysis
  - r94io
  - 读数据
  - 径向分布
  - 镜像
  - 八面体
  - INFO.summary
  - 能量收支
  - 3D 看图
  - 历史曲线
  - 激光功率曲线
when_to_use: |
  1. 用户要看 3D 算例的结果（"温度分布怎么画"、"B 文件怎么读"、"把对称块拼成整靶"）
  2. 用户问输出文件是什么（"B6e-09 是什么"、"<时间>.d 里为什么是空的"、"RESTART 里有什么"）
  3. 用户要自己写脚本分析 3D 数据（Python 读 r94A、按 cell.id 统计区域、能量收支）
  4. 用户要用 GUI（mpp26_22/rgl4view/Table/scanoutput）或 26_M3DPPS 的工具（r(i,t)、对称性分析、二维投影）
  5. 用户要用 output.csv 画激光功率、能量、步长曲线（出版图直接给 tools/plot_3d_history.py）
when_not_to_use: |
  - 1D（fort.10）热图/剖面、2D mpp22 云图 → multi-visualize
  - 出版级/PRL 风格曲线图 → multi-prl-figure（数据可以来自本 skill 的提取结果）；例外：3D 的
    能量/激光功率历史曲线已按该配方封装为 tools/plot_3d_history.py，直接用本 skill
  - 跑算例、续算、CRASH BY、排错 → multi-3d-case-runner
  - 物理量的含义与算法（Tr 怎么算、ssi_pnodes 什么意思） → multi-3d-physics
layer: tool
phase: 1
status: stable
created: 2026-12-22
last_updated: 2026-12-23
owner: claude
---

# multi-3d-postproc — MULTI-3D 结果后处理

## 1. 角色与边界

### 1.1 我是做什么的

把一次 3D 运行的产物变成能看、能分析的东西：讲清每个输出文件、给出读数据的方法（附带的 Python
读取器）、GUI 工具的操作流程与 M3DPPS 诊断工具。对实际数据的结论必须来自真实读取，不凭印象报数。

### 1.2 我不做什么

| 用户问题类型 | 归属 skill |
|---|---|
| 1D 热图/剖面、2D mpp22 云图 | `multi-visualize` |
| 出版级曲线图风格 | `multi-prl-figure` |
| 运行、续算、排错 | `multi-3d-case-runner` |
| 物理量定义与算法 | `multi-3d-physics` |

## 2. 行为协议

### 2.1 接到查询时（on_query）

1. **理解意图**：文件含义 / 读数据 / GUI 操作 / 诊断工具。
2. **检索本 skill 的 knowledge/**：`grep` 关键词（文件名、工具名、变量名）。
3. **回答格式**：
   ```
   <直接答案>

   > **锚点**: MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L113-L145（或 MULTI-3D_manual_zh.pdf §12.3）
   > **相关工具**: .claude/skills/multi-3d-postproc/tools/r94io.py
   > **相关陷阱**: agent/pitfalls/m3d-xxx.md（如适用）
   ```

### 2.2 接到执行任务时（on_run / on_analyze）

1. **确认算例与时刻**：`ls <算例>` 看有哪些 `B<时间>`；读 `output` 尾部确认是否已结束（未结束时数据仍在更新，要说明）。
2. **只读分析**：用 `tools/r94io.py`（`load`、`as_dict`、`load_case_dump`）读数据；脚本与输出放在算例目录**之外**
   （如 /tmp 或用户指定的目录），不在算例目录里留文件。
3. **处理 output.csv**：先按步号去重取最后一条（见 `knowledge/pitfalls.md`），再画图/积分。
4. **GUI 任务**：按 `knowledge/gui_workflow.md` 给步骤；菜单名取自源码，未实际点击验证的要说明。
5. **报告**：给出图/数据 + 关键数字（节点数、单元数、极值）+ 用了哪个 `B<时间>`、哪套网格（cn1/cn2）。

**禁令**：
- ❌ 不在算例目录里运行生成文件的操作（会被下一次 Clear 删掉，也可能干扰正在运行的算例）
- ❌ 不启动算例、不替用户执行 Manager2015 RUN/CLEAR
- ❌ 算例还在运行时不对其下结论

### 2.3 知识库未覆盖时（on_unknown）

**严格禁止**编造答案：

1. 老实告诉用户："本 skill 当前知识库未覆盖此问题"
2. 解决路径：`od -c`/`strings` 看文件头；读 `r94/lib-4.3/IO.r`、`r94/multi_data-2.3/`、`r94/mpp26-2.2/`；
   中文手册 `manual_zh/chapters/ch12_postproc.tex`；`agent/pitfalls/`
3. **询问用户**："要不要我把这个新知识点按模板补进知识库/陷阱库？"
4. 用户同意 → 按模板追加，并跑 `python3 agent/check_anchors.py`

## 3. 知识维护规则

- 格式以源码为准（`IO.r` 的 sgraba/scarga、`binary_output.r` 的成员清单），带行号。
- 3D 锚点前缀固定 `MULTI-3D.2026.2/`；改动后 `python3 agent/check_anchors.py` 必须是"问题 0 处"。
- `tools/r94io.py`、`tools/make_figs.py` 是从中文手册目录收编的副本（原件在
  `$MULTI3D_ROOT/manual_zh/`）；改了副本要同步原件，反之亦然。
- `tools/plot_3d_history.py` 是本 skill 原生的（手册目录没有对应原件）：配方来自 multi-prl-figure，
  那边的风格规则改了要同步改它。
- 发现新坑 → 按 `agent/TEMPLATES/pitfall.md` 追加到 `agent/pitfalls/`，并在 `agent/LESSONS_LEARNED.md` 登记。

## 4. knowledge/ 与 tools/ 索引

| 文件 | 内容 | 当前状态 |
|---|---|---|
| `knowledge/overview.md` | 输出文件一览、输出节奏、output.csv 各列、三条看结果的路线、与 2D 的差异 | stable |
| `knowledge/data_formats.md` | r94A 字节布局、B<时间> 成员表、MF01/MF02 目录、RESTART/solid3d 成员、真实读取示例 | stable |
| `knowledge/gui_workflow.md` | X11 消息机制、mpp26_22 菜单与操作步骤、场景文件、M3DPPS 工具表 | stable |
| `knowledge/python_recipes.md` | r94io.py API、径向分布、八面体镜像、区域统计、RESTART、output.csv 去重（含 pandas 的 `dt` 列名坑）与能量收支、pgfplots、历史曲线出版图一条龙 | stable |
| `knowledge/pitfalls.md` | 后处理类踩坑摘要索引 | stable |
| `tools/r94io.py` | r94A 二进制读取器（30 行核心，依赖 numpy） | stable |
| `tools/make_figs.py` | 从算例生成径向分布/整靶散点/网格截面三张图的示例脚本（单元数现算；两套 matplotlib 不配套时自动以 `-s` 重启；标注锚点按球形腔几何） | stable |
| `tools/plot_3d_history.py` | 读 output.csv（去重、×nsym 换算成整靶）→ PRL 风格双面板历史图 + summary；程序化重叠检测，CLEAN 退出 0 / COLLISION 退出 2 | stable |

## 5. 示例问答（作为基准）

### Q1: B6e-09 是什么？怎么读？
**A**: 6 ns 时刻的三维场，r94 私有二进制格式 `r94A`。成员有节点量 `r`（坐标）、`T`、`Tr` 和单元量
`depo`、`rho`、`zeff`、`int`、`f1..f5`（各材料分密度）；`cn` 成员是连接关系所在的文件名
（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L113-L145`）。用
`tools/r94io.py`：`r94io.as_dict(r94io.load("…/B6e-09"))`。注意数组是 float32、项头是两个 8 字节整数。
详见 `knowledge/data_formats.md`。

### Q2: <时间>.d 里怎么都是 0？
**A**: `<时间>` 与 `<时间>.d` 只是为了让 MULTI-2D 的工具（Table、mpp22）能认出这个算例而写的空壳目录，
真实数据在 `B<时间>` 里（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L85-L96`）。
读数据请走 B 文件。

### Q3: 没有 GUI 的机器上怎么画电子温度的径向分布？
**A**: `python3 tools/make_figs.py <算例目录> <输出目录>`，或照 `knowledge/python_recipes.md` 的十几行示例：
读 B 文件 → `r = np.asarray(d["r"]).reshape(-1,3)` → `rad = sqrt((r**2).sum(1))` → 对 `d["T"]` 作散点图。
输出的图如果要进论文，转 multi-prl-figure 的风格。

### Q4: 3D 算例跑完了，直接要一张能量/激光功率的出版图
**A**: `python3 tools/plot_3d_history.py <算例目录> <输出目录> --nsym 48 --t-end 10.4`（输出目录放在算例目录之外）。
产出 `<算例名>_history_pub.png`（4.8×5.9 in 双面板）和 `<算例名>_history_summary.txt`（激光能量、吸收率、
末态内能/动能、鬼能量极值、步数、dt 范围）。退出码 2 = 重叠检测没过，summary 末尾有 COLLISION 明细，
要人工看图处理，不能当发布件。output.csv 的功率/能量是对称块内的值，脚本按 `--nsym` 乘成整靶等效值。

## 6. 维护日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（MULTI-Expert v1.1：knowledge 5 篇 + tools 2 个；任务测试=用 r94io.py 读取真实运行产物核对） | claude |
| 2026-12-22 | 新增 tools/plot_3d_history.py（PRL 风格历史曲线一条龙；在 1G_25k 完整数据与 MG_130k 进行中数据上实测 CLEAN 并目检）；登记 output.csv 列名 `dt` 撞 pandas `.dt` 访问器的坑 | claude |
| 2026-12-22 | 修复 make_figs.py：标题单元数从数据现算（原写死 1G_25k 的 24178）、标注加白底、两套 matplotlib 不配套时自动以 `-s` 重启、自建输出目录；同步 manual_zh 原件 | claude |
| 2026-12-23 | 升 **stable**（用户指示；ARCHITECTURE §7 三项验收均过：触发测试 T11 5/5、任务测试 T4–T10、锚点全量机检 0 问题） | claude |

## 7. 待办与已知问题

- [x] 触发测试通过（2026-12-23）：新会话里"B 文件怎么读"→ 本 skill 被选中
- [ ] GUI 菜单文字来自源码，未在实际 X 会话里逐项点击验证
- [ ] `mpp26_procedures/` 场景文件内写死的算例路径与时刻：待验证
- [x] 已升 stable（2026-12-23，用户指示；T11 触发测试通过）
