# MULTI-Expert — 项目计划与状态跟踪

> 本文件是 MULTI-Expert skill 系统的指挥塔。
> 用户问"做到哪了 / 下一步是什么"时，先读本文件。

---

## 1. Dashboard

| 项 | 状态 |
|---|---|
| 治理骨架（agent/） | ✅ 完成（2026-08-11） |
| 陷阱库（12 条初始） | ✅ 完成（2026-08-11） |
| 知识层 skill（5） | ✅ 完成（2026-08-11） |
| 工具层 skill（2） | ✅ 完成（2026-08-11） |
| 操作层 skill（2） | ✅ 完成（2026-08-11） |
| ZCode 发现兼容 + CLAUDE.md/AGENTS.md | ✅ 完成（2026-08-11，.zcode/skills 软链） |
| 自检验收（§4 测试集） | 见 §4 逐项记录 |
| **MULTI-3D 扩展（v1.1）**：5 个 `multi-3d-*` skill + 15 条陷阱 + 锚点机检脚本 | ✅ 内容完成（2026-12-22）；锚点全量机检 0 问题；触发测试 5/5 通过（2026-12-23）；5 个 skill 已升 stable（2026-12-23） |
| 挂载到 MULTI-3D.2026.2 树 + 镜像仓同步 | ✅ 完成（2026-12-22）；镜像仓改动未提交，等用户确认后 commit/push |

## 2. Skill 状态表

| Skill | 层 | status | 完成日期 | 备注 |
|---|---|---|---|---|
| multi-architecture | 知识 | stable | 2026-08-11 | knowledge 5 篇；锚点全量机检通过 |
| multi-eos-format | 知识 | stable | 2026-08-11 | knowledge 4 篇；T3 任务测试通过 |
| multi-opacity | 知识 | stable | 2026-08-11 | knowledge 4 篇 |
| multi-1d-ife | 知识 | stable | 2026-08-11 | knowledge 5 篇；T2 佐证 |
| multi-materials-db | 知识 | stable | 2026-08-11 | knowledge 5 篇 |
| multi-table-tools | 工具 | stable | 2026-08-11 | knowledge 4 篇；T3 任务测试通过 |
| multi-visualize | 工具 | stable | 2026-08-11 | knowledge 4 篇；T2 任务测试通过 |
| multi-material-migration | 操作 | stable | 2026-08-11 | knowledge 4 + examples 1 + recipes 2；T1 演练通过（Gd 复查 ACCEPT 19/19） |
| multi-case-runner | 操作 | stable | 2026-08-11 | knowledge 4 + examples 2 + recipes 2；T2 任务测试通过 |
| multi-prl-figure | 工具 | stable | 2026-09-22 | 单文件 SKILL.md（IM_tool PRL 配方，用户三轮指正收敛 + 09-22 增补）；v1.0 文档漏记，v1.1 补登 |
| multi-3d-architecture | 知识 | **stable** | 2026-12-23 | v1.1 新增；knowledge 7 篇；T7 锚点机检通过；触发测试 ✓（2026-12-23） |
| multi-3d-physics | 知识 | **stable** | 2026-12-23 | v1.1 新增；knowledge 6 篇；代码片段逐字节比对；触发测试 ✓（2026-12-23） |
| multi-3d-materials | 知识 | **stable** | 2026-12-23 | v1.1 新增；knowledge 5 篇；触发测试 ✓（2026-12-23） |
| multi-3d-postproc | 工具 | **stable** | 2026-12-23 | v1.1 新增；knowledge 5 篇 + tools 3（r94io.py、make_figs.py、plot_3d_history.py）；T6 用真实产物核对；触发测试 ✓（2026-12-23） |
| multi-3d-case-runner | 操作 | **stable** | 2026-12-23 | v1.1 新增；knowledge 5 + recipes 4 + examples 2；T4/T5 任务实测；触发测试 ✓（2026-12-23） |

**状态判据**（ARCHITECTURE.md §7）：draft=骨架；beta=knowledge 齐+问答测试；stable=通过 §4 验收。
2026-08-11 §4 全部验收项通过，9 个 skill 统一升 stable；multi-prl-figure 于 2026-09-22 定稿。
2026-12-22 新增的 5 个 `multi-3d-*` skill 先置 beta：知识齐、锚点机检过、任务测试已做；
触发测试于 2026-12-23 通过（T11）后按用户指示升 **stable**（ARCHITECTURE §7 三项验收均过；试用中若发现问题可降回 beta）。

## 3. 决策记录

| 编号 | 日期 | 决策 | 来源 |
|---|---|---|---|
| D-001 | 2026-08-11 | 仿 FLASH-Expert 架构建 MULTI-Expert（9 skill：5 知识+2 工具+2 操作） | MULTI_Skill_规划文档.md §2/§4 |
| D-002 | 2026-08-11 | 工具实体不移动，skill 只写调用约定 | MULTI_Skill_规划文档.md §9 |
| D-003 | 2026-08-11 | 知识条目写"摘要+锚点"，一手来源是项目根 4 份治理文档 | MULTI_Skill_规划文档.md §9 |
| D-004 | 2026-08-11 | 2D 算例运行验证本轮不逐一实测，知识条目注明 | MULTI_Skill_规划文档.md §9 |
| D-005 | 2026-08-11 | 主位置 `.claude/skills/`；ZCode 兼容用 `.zcode/skills` 软链（如客户端需要） | MULTI_Skill_规划文档.md §7 |
| D-006 | 2026-12-22 | v1.1：新增 5 个 `multi-3d-*` skill（3 知识 + 1 工具 + 1 操作）覆盖 MULTI-3D.2026.2；既有 2D/1D skill 只补 3D 边界声明、不改知识内容 | 用户 2026-12-22 指示"升级 MULTI-Expert，补充现在缺失的部分" |
| D-007 | 2026-12-22 | skill 真身与治理目录仍只在 MULTI-2D.2026.3；MULTI-3D.2026.2 树只放 15 个挂载软链与入口提示 CLAUDE.md/AGENTS.md | 既有打包约定（源项目唯一权威、镜像仓定期同步）；ARCHITECTURE §10 |
| D-008 | 2026-12-22 | 3D 锚点一律带 `MULTI-3D.2026.2/` 前缀；镜像仓新增路径变量 `$MULTI3D_ROOT` | 两套树同名文件内容可能不同（m2d-core-9.1 材料文件已不同） |
| D-009 | 2026-12-22 | `agent/check_anchors.py` 作为常设机检门：改动 skill/治理文档后必跑，标准"问题 0 处" | v1.0 的机检脚本未保留，TiCheck 路径过时 4 个月未被发现 |
| D-010 | 2026-12-22 | 停 MULTI 进程只按 PID + /proc/PID/cwd，禁止按名字/模式批杀 | 2026-12-21 `pkill -x multi3d` 误杀用户运行（agent/incidents/） |

## 4. 验收测试集（自检用）

### 4.1 触发测试（应命中对应 skill）

各 skill 的 description/triggers 已核对覆盖以下句子（description 均 <1024 字符、
前 250 字符前置核心触发词，符合 ZCode 呈现规则）：

- [x] "这个 IEOS 文件格式对不对" → multi-eos-format / multi-table-tools（双命中，符合预期）
- [x] "帮我加一种新材料 Ta" → multi-material-migration（triggers 含"加一种材料"）
- [x] "跑一下 TiCheck" → multi-case-runner（triggers 含"跑一下"/"TiCheck"）
- [x] "画密度热图" → multi-visualize（triggers 含"密度热图"/"画图"）
- [x] "MULTI 有哪些材料可用" → multi-materials-db（triggers 含"有哪些材料"）
- [x] "多群不透明度怎么用" → multi-opacity（when_to_use 逐字覆盖）

### 4.2 任务测试

- [x] T2：官方 1D 算例 2015CPC 跑通（normal termination，能量误差 9.3e-13，到达 texit=610 ps，
  153 条记录）+ plot_1d_validation.py 出图（density_heatmap.png / profiles_mid.png；
  剖面物理合理：烧蚀压 ~18 Mbar、冕区 Te~1200 eV、中间时刻 0.304 ns∈45-55% 区间）——2026-08-11
- [x] T3：Multi_BACK 原始文件验证——mat_Ti/Ti_eos 原件正确报出 `头行长度=61 != 60`（CRLF），
  fix_multi_file.sh 修复后 Ti_eos（IEOS 45×100）与 V_Z.dat（Zeff sgo 22×21，
  type ` 0.60000000E+01`）全部通过，退出码 0——2026-08-11（/tmp/skill_accept 副本上操作，未动源库）
- [x] T1：端到端迁移验收演练——以 Gd 复查形式新起子 agent（提示词按规范 §5 模板），
  独立检查 A1-A2/B1-B6/C1-C3/D1/E1-E4 共 19 项全部 PASS → **ACCEPT**
  （含与 hyades 源表绝对值对照：dP/P 中位 0.37%、最大 2.95% ≤3%）——2026-08-11

### 4.3 文档完备性

- [x] 锚点全量机检：9 个 skill + 12 条 pitfalls 的 **148 个 `文件:行号` 锚点全部真实存在
  且行号合法**（2026-08-11 脚本全量验证，非抽样）；每个 knowledge 文件 ≥3 锚点或有 § 文档锚点

### 4.4 MULTI-3D 扩展（v1.1，2026-12-21 ~ 12-22）

- [x] T4：命令行编译并运行 3D 算例（/tmp 副本，未动 `cases/`）：`x.2.library` 约 6 s、
  `x.2.build multi3d` 链接成功；无 GUI 运行 M3D_spherical_turbo 75 s 跑 20 步，产出 RESTART/B 文件——2026-12-21
- [x] T5：`work/Manager2015 RUN/CLEAR <算例目录>` 在未设 DISPLAY 时可用——2026-12-21
- [x] T6：`multi-3d-postproc/tools/r94io.py` 读取真实运行产物：B0（5634 节点/24178 单元）、
  B6e-09 与 B1e-08（5953/25747）、RESTART46、solid3dA；能量收支 62.5 kJ 注入 → 30.6 kJ 内能 + 9.3 kJ 动能——2026-12-22
- [x] T7：锚点全量机检（`agent/check_anchors.py`）：15 个 skill + `agent/*.md`，**916 个源码锚点 +
  274 个文档锚点，问题 0 处**（2026-12-22；非抽样）——同时暴露并修正既有 skill 4 处过时的
  `validation_cases/TiCheck` 锚点
- [x] T8：r94 插值函数对 `dtmax` 示例表的实测（临时程序，/tmp）：出厂表恒返回 1e18、
  两点表恒定 20 ps、三点表线性放宽——2026-12-22
- [x] T9：一次完整 3D 运行的判读：M3D_spherical_1G_25k（470 步、26 min 44 s、CPU 1592 s、
  20 处 CRASH BY 全部被引擎消化）——作为 multi-3d-case-runner 的 examples/spherical_1G_25k_run.md
- [x] T10：后处理工具在第二组数据上的任务测试：`make_figs.py` 在 MG_130k（solid3dA 103263 单元）上出图、
  标题单元数正确（修复前写死 24178）；`plot_3d_history.py` 在 MG_130k 完整数据上重叠检测 CLEAN——2026-12-22
- [x] T11：触发测试（2026-12-23，在 3D 树项目里新建 5 个会话，各发一句、只许加载一个 skill）——**5/5 命中**：
  "3D 有哪些模块"→ multi-3d-architecture；"ngflag 是什么"→ multi-3d-physics；
  "3D 的腔壁是什么材料"→ multi-3d-materials；"B 文件怎么读"→ multi-3d-postproc；
  "跑一下 M3D_spherical_turbo"→ multi-3d-case-runner（未命中 multi-case-runner；测试中未启动任何算例）。
  测试会话已改名归档。一次通过只说明这 5 句的触发词有效，不是对任意措辞的保证。

## 5. 进行中工作流（skill 系统之外）

| 工作流 | 状态 | 位置 |
|---|---|---|
| MULTI1D 自适应反演平台 | **M0–M5 首战闭环完成（2026-09-01）**：G3 0/4、G4 1/4——波形修正未过实用门（信息量上限，非平台缺陷）；后续方向 A–D 待用户裁定 | `inversion/PLAN.md` §9.3 |
| TVV 复现工程（廖棱锐 PoF 2024 方法全量复现） | **T0–T5 全部完成（2026-09-06），A1–A5 验收全过**：σ₁ 94.6%、影响窗 [0,3.5] ns、可达设计=标量设计——与反演平台"可辨识信息≈一个标量"双链闭合；A–D 裁定证据输入就绪（REPORT §四，倾向 B） | `tvv_reproduction/PLAN.md`、`docs/REPORT.md` |

待用户裁定/复核：① inversion A–D 方向（含 TVV 新证据）；② TVV 三图人工判读；
④ cBN 偏硬
+8~10% 裁定；⑤ Hugoniot 人工闸门欠账（Silica/CH/SilicaFEOS/ParyleneHub）；
⑥ N/O 首步 NaN 待查；⑦ HOPG 新设计需求待提；
⑧ **（2026-12-22 新增，2026-12-23 已解决）两个工具脚本仍用平铺路径**：`work/eos_opacity_tools/run_all_cases.sh` 遍历 `validation_cases/*Check`、`batch_migrate.py` 从 `validation_cases/TiCheck` 拷模板——2026-08-13 目录按材料归组后前者匹配不到任何算例、后者找不到模板。用户 2026-12-23 指示继续后已修复并验证（通配符展开 73 个；`make_case` 临时目录实测），改前备份 `*.bak_flatpath_20261223`；完整批量运行未执行（见 agent/pitfalls/validation-cases-regrouped-by-material.md）；
⑨ **（2026-12-22 新增）`cases/M3D_spherical_MG_130k` 续算**：该运行在 2026-12-21 12:54 被
AI 的 `pkill -x multi3d` 误终止于第 46 步（t=0.52 ns），RESTART1–4 完好。**用户已决定续算：2026-12-22 13:06 启动（PID 2076840），从 RESTART4（step 40）接上，首步 step 41**（见 agent/incidents/2026-12-21_pkill-killed-mg130k-run.md §5）。13:48 进度：step 178、t=4.26 ns、dt 已放宽到 37 ps、CRASH BY 0。**用户要求定时巡检 + 跑完自动出图**：2026-12-22 13:51 建自动化`automation-37cc2d3a-b3ad-4f5d-8488-07989c665691`（每 30 分钟；只读检查；正常结束 → 出图到 `MULTI-3D.2026.2/postproc/M3D_spherical_MG_130k/` 并自暂停；中断/异常 → 只报告并自暂停，**不自动续算**，按铁律 2 由用户决定）。**结果**：15:35:07 正常跑完（500 步、10.07 ns、CRASH BY 18、3.5 MJ 脉冲、吸收率 0.989、内能 2.068 MJ / 动能 0.303 MJ）；巡检 4 次后自动化已自暂停；后处理图在上述目录（历史曲线图重叠检测 CLEAN）。

## 6. 变更日志

| 日期 | 改动 |
|---|---|
| 2026-08-11 | 初始创建；治理骨架（ARCHITECTURE/TEMPLATES/LESSONS/pitfalls 12 条）完成 |
| 2026-08-11 | 9 个 skill 全部实施完成（5 知识+2 工具+2 操作，共 41 个知识文件 + examples/recipes）；.zcode/skills 软链建立；CLAUDE.md/AGENTS.md 写入；T2/T3 任务测试通过、锚点全量机检通过；全部置 beta |
| 2026-08-11 | T1 演练通过（Gd 复查子 agent ACCEPT 19/19）；§4 验收测试集全部通过；9 个 skill 统一升 **stable** |
| 2026-08-14 | 经验沉淀：EOS 转换一律用 EOS-tools（用户指定唯一信任工具）——L-008 强化（LESSONS_LEARNED）、铁律 6（CLAUDE/AGENTS）、multi-table-tools（SKILL on_run + §3 + pitfalls）、multi-eos-format pitfalls、multi-material-migration（S1 + 新增 S4a 转换正确性加验：源表绝对值对照 + PdV 检查）；FEOS 自带转换器禁令全层引用 |
| 2026-09-01 | 新工作流登记：MULTI1D 自适应反演平台（inversion/，计划定稿 M0） |
| 2026-09-01 | 反演平台 M1+M2 落地：base 零差异复现、G1 sanity 3/4 入门+385 边缘（密集网格证优化器正确，偏移源于 DTW 口径+人工取整，见 inversion/PLAN.md §9.1）；工程教训：matplotlib mathtext 线程不安全 |
| 2026-09-01 | 反演平台 M3 完成：合成恢复 G2a 7/8、G2b 分层（A 过/C 边缘/B 简并）；口径定版 dtw 主 + χ² 接受带；b0/b1/b2 三角简并确认为物理上限（报告 inversion/docs/M3_synthetic_recovery.md） |
| 2026-09-01 | 反演平台 M4/M5 完成：G3 0/4、G4 1/4；结论=Us 对 Tr(t) 可辨识信息≈一个标量，四发无共性系统修正（docs/M4M5_real_campaign.md） |
| 2026-09-06 | 新工作流登记并当日收官：TVV 复现工程（廖棱锐 PoF 2024 时变 Volterra 方法，decay-wave 385 工况，~2080 次仿真）。A1–A5 全过；与反演平台双链闭合（σ₁ 94.6%、零响应边界 3.5 ns、可达设计=标量）；两项修订性发现（M3 B 构型简并=参数化口径非信息上限；核线性化域 δTr≤15-20 eV）。文献线：源文章全文+笔记存 work/reference_papers/liao_pof2024/ |
| 2026-09-06 | split_ieos 离子表 2.25 倍 bug 批量重拆收官：实际带毒 65 张（含库存老表，多于预估 47），65/65 安装+四道验证+终态复核 q=1.0000，备份 65 对；Hugoniot 不重验；历史 TI 列 ÷2.25 可线性修正，复核清单与报告 work/resplit_ionfactor/REPORT.md |
| 2026-12-21 | MULTI-3D.2026.2 到货并安装（$MULTI3D_ROOT，首个正式版 3D 程序）；完成 102→103 页中文手册 `manual_zh/`（16 章 + 3 附录，附 r94io.py 读取器）；**事故**：AI 测试命令行运行时用 `pkill -x multi3d` 误杀用户的 M3D_spherical_MG_130k 运行（见 agent/incidents/2026-12-21_pkill-killed-mg130k-run.md） |
| 2026-12-22 | **MULTI-Expert v1.1**：新增 5 个 `multi-3d-*` skill（38 个 md、约 5300 行；knowledge 28 篇 + recipes 4 + examples 2 + tools 2）；陷阱库 +15（12 条 `m3d-*` + 误杀进程 + 目录归组 + r94 `~` 语义）；新增 `agent/check_anchors.py` 并全量机检（916+274 锚点，0 问题）；修正既有 skill 过时路径（`validation_cases/TiCheck` → `Ti/TiCheck`，`<X>Check` → `<X>/<X>Check`，22 个文件）；给 9 个既有 skill 补 3D 边界声明；ARCHITECTURE 升 v1.1；补登 multi-prl-figure；3D 树挂载 15 个 skill 软链并写入 CLAUDE.md/AGENTS.md；中文手册勘误 5 处（混合长度公式、模块目录数、算例差异范围、`~` 语义、变量命名提醒）并重编译 |
| 2026-12-22 | **postproc 新工具**：`multi-3d-postproc/tools/plot_3d_history.py`（读 output.csv 去重、×nsym 换算整靶、PRL 风格双面板历史图 + summary；程序化重叠检测 CLEAN=0/COLLISION=2；1G_25k 完整数据与 MG_130k 进行中数据实测 CLEAN 并目检）；登记进 SKILL.md §4/Q4、python_recipes §3.5/§3.9；陷阱库补 pandas 列名 `dt` 撞 `.dt` 访问器；**multi-prl-figure 规则 22 + L-018**（重叠检测盒必须含刻度标签与轴标，图例不得默默外移）；锚点机检 927+275、0 问题；镜像已同步未提交。MG_130k 巡检自动化建立（见 §5 ⑨） |
| 2026-12-22 | **make_figs.py 修复**（标题单元数现算、标注白底、两套 matplotlib 不配套时自动 `-s` 重启、自建输出目录；同步 `manual_zh/` 原件）；手册更正两处图注（区域表与网格图出自 1G_25k 而非未运行过的 MG_25k；三角形数 1328→1927）并重编（103 页）；陷阱库 +1（`python-dual-matplotlib-mplot3d-conflict`，共 82）、L-019；case-runner 知识补密集重试与结束判据；事故记录补 MG_130k 续算结果 |
| 2026-12-23 | 用户指示“继续做”：修复两个过时路径的工具脚本（`run_all_cases.sh` 通配符、`batch_migrate.py` make_case；备份 `*.bak_flatpath_20261223`；通配符展开 73 个、make_case 临时目录实测；完整批量运行未执行）；T11 触发测试 5/5 通过（新建会话法）；v1.1 分支并入 main 并推送 |
| 2026-12-23 | 5 个 `multi-3d-*` skill 由 beta 升 **stable**（用户指示；38 个文件的 status 字段、SKILL.md 索引表与待办、ARCHITECTURE、CLAUDE.md/AGENTS.md 同步） |
