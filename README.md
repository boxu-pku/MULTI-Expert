# MULTI-Expert — MULTI-2D / MULTI-IFE / MULTI-3D AI 专家 Agent 系统

> 多 harness 通用的多 skill 架构（Claude Code / ZCode / DSH / Codex CLI），
> 为 MULTI 家族用户提供**物理问答、表工具、算例运行、结果可视化、材料迁移**的一站式 AI 辅助：
> MULTI-2D（r94 体系）、MULTI-IFE-2015（一维程序）与 MULTI-3D.2026.2（三维程序，v1.1 新增）。
>
> 镜像来源：本仓库是源项目中 `.claude/skills/` + `agent/` 治理体系的发行镜像；真身在 `skills/` 目录。

---

## 1. 这是什么

MULTI-Expert 是一套**文件化的 AI 知识库系统**，由 15 个专门 skill 组成
（8 知识 + 4 工具 + 3 操作），覆盖 MULTI 1D/2D/3D 程序的模块体系、数据表格式、不透明度模型、
材料库、算例运行与可视化。agent 根据问题自动匹配 skill，给出**带字节级格式细节、带为什么、
带诊断流程、带源码行号锚点**的专业回答。

**它不是**：联网 Web 服务、RAG 数据库、需要训练的模型。

**它是**：一组精心组织的 markdown 知识文件 + 少量可直接运行的脚本，
真身在 `skills/`，用 `./install.sh` 挂载到各 harness 的 skills 目录。

## 2. 包含什么

### 知识层（8 个）— 回答"MULTI 怎么工作"

| Skill | 覆盖 | 典型触发 |
|---|---|---|
| `multi-architecture` | r94 模块体系、编译链（boot-3.2/x.2.*）、2D 核心模块族、GUI | "模块怎么组织的"、"x.2.build 做了什么" |
| `multi-eos-format` | IEOS/mgo/sgo 字节级格式、单位换算、电子/离子表拆分 | "这个 IEOS 文件格式对不对"、"head line size != 60" |
| `multi-opacity` | 单群/多群输运模型、freepath/opafun、四个不透明度数据源 | "多群不透明度怎么用"、"opc 表是什么" |
| `multi-1d-ife` | m150304.f95 输入卡、六表加载、群结构推导、fort.10/11 输出 | "eeos_file 怎么填"、"群数怎么来的" |
| `multi-materials-db` | 2D/1D 材料库总账（79 种，分类/位置/网格/验收状态） | "MULTI 有哪些材料可用"、"Ta 有多少群" |
| `multi-3d-architecture` | MULTI-3D 模块清单、算例 20 个 .r 文件、state/thermo/ctrl、时间步引擎（段/重试/RESTART 续算）、网格与对称块、ALE | "3D 有哪些模块"、"一段是多少步"、"为什么只算 1/48" |
| `multi-3d-physics` | 3D 一步的物理：激光与射线追踪、多群 Sn 辐射输运（ng/ngflag）、热传导限流、SSI 与鬼能量、流体子循环 | "ngflag 是什么"、"激光光束怎么定义"、"鬼能量" |
| `multi-3d-materials` | 3D 的声明式 material()、MPQEOS 物态表、SNOP 不透明度表、表生成（26_EOSOPA）、加新材料 | "3D 腔壁是什么材料"、"opa 表多少群"、"给 3D 加材料" |

### 工具层（4 个）— 表与图

| Skill | 功能 |
|---|---|
| `multi-table-tools` | 表验证/修复/转换/拆分；`tools/` 内收编了 eos_opacity_tools 全套脚本（check/fix/split/opc2sgo/hugoniot 系列） |
| `multi-visualize` | 1D 标准出图 v1.0（9 张/例；实体在 MULTI1Dvisual utils/standard_visuals）+ 验收剖面；2D mpp22 入口 |
| `multi-prl-figure` | 出版级曲线图（IM_tool PRL 配方：15/12/10.5 字号、仅左下刻度、图例进空白区、英文标签） |
| `multi-3d-postproc` | 3D 输出文件、r94A 二进制读取（`tools/r94io.py`）、mpp26/rgl4view GUI、M3DPPS 工具、Python 分析配方、PRL 风格历史曲线出版图（`tools/plot_3d_history.py`） |

### 操作层（3 个）— 端到端流程

| Skill | 功能 |
|---|---|
| `multi-material-migration` | 2D/1D 新材料端到端迁移（S1-S9 + 子 agent 验收 + 人工确认闸门） |
| `multi-case-runner` | 跑 1D/2D 算例（RUN 脚本/ktag/output 判读/CLEAR 规则） |
| `multi-3d-case-runner` | 跑/监控/续算/清理/排错 3D 算例（M3D_*），批处理，改算例流程单 |

> 5 个 `multi-3d-*` skill 为 v1.1 新增，状态 **stable**（2026-12-23 升级）：知识齐、锚点全量机检通过、任务测试已做，
> 触发测试已通过（2026-12-23，5/5 命中；判据见 `agent/ARCHITECTURE.md` §7）。

### 配套知识资产

| 内容 | 位置 |
|---|---|
| 82 条陷阱库（持续增补；MULTI-3D 的以 `m3d-` 开头） | `agent/pitfalls/` |
| 经验沉淀 | `agent/LESSONS_LEARNED.md` |
| 架构与项目状态 | `agent/ARCHITECTURE.md`、`agent/PROJECT_PLAN.md` |
| 事件复盘（双温 sloshing、pkill 误杀用户运行） | `agent/incidents/` |
| 流程提案（quiet-start 等） | `agent/proposals/` |
| 知识条目/陷阱/skill 模板 | `agent/TEMPLATES/` |
| 锚点机检脚本（改 skill 后必跑） | `agent/check_anchors.py` |
| 8 份一手治理文档 + MULTI-3D 中文使用手册（PDF） | `docs/` |

## 3. 安装

```bash
git clone git@github.com:boxu-pku/MULTI-Expert.git
cd MULTI-Expert
./install.sh                    # 用户级：~/.claude/skills, ~/.zcode/skills, ~/.agents/skills
./install.sh --scope project    # 或项目级：当前目录 .claude/skills 等
./install.sh --project /path/to/multi-repo    # 挂到指定的 MULTI 目录（2D 树、3D 树都可以）
./install.sh --copy             # 复制模式（不支持符号链接的环境）
./install.sh --uninstall        # 按安装方式移除
```

安装 = 把 `skills/<name>` 挂载到各 harness 的 skills 目录（默认符号链接）。
更新方式：`git pull` 后符号链接自动生效（`--copy` 模式需重跑 `./install.sh`）。

同一套 skill 可以同时挂到 MULTI-2D 与 MULTI-3D 两棵程序树；在任意一棵树下开会话都能用到全部 15 个 skill。

## 4. 本机路径对照（变量约定）

skill 文本中的机器相关路径一律写成变量（约定见 `multi_env.sh`）：

| 变量 | 本机实际路径（源项目） | 含义 |
|---|---|---|
| `$MULTI_ROOT` | `/home/ubuntu/local/MULTI-2D.2026.3` | MULTI-2D 主项目（r94、work/、cases、validation_cases；skill 真身与 `agent/` 治理目录也在这里） |
| `$MULTI3D_ROOT` | `/home/ubuntu/local/MULTI-3D.2026.2` | MULTI-3D 程序树（3D 源码、十个 `M3D_*` 算例、材料表、中文手册源文件） |
| `$MULTI_LIBS` | `/home/ubuntu/local` | 外部工具安装前缀（EOS_converter_xubo/EOS-tools、newmulti/Multi_BACK、FEOS、IM_tool…） |
| `$MULTI_APP` | `/home/ubuntu/myapp` | 自研软件（MULTI1Dvisual GUI） |

在源项目里工作时 `source multi_env.sh` 即可还原全部路径。

注意：
- `skills/multi-table-tools/tools/` 里的脚本是从源项目
  `$MULTI_ROOT/work/eos_opacity_tools/` **收编的副本**（源项目铁律：原位置文件
  不得移动）；脚本内部的批处理默认路径是本机事实，跨机器使用时需自行调整。
- markdown 文本（含 `agent/pitfalls/`）里的本机路径已统一替换为上述变量；
  指向 MULTI-3D 源码的锚点写成 `MULTI-3D.2026.2/<相对路径>:L<行>`（相对 `$MULTI3D_ROOT`），
  不带前缀的锚点相对 `$MULTI_ROOT`（见 `agent/ARCHITECTURE.md` §3）。

## 5. 与源项目的关系

- 源项目（`$MULTI_ROOT`）是**唯一权威**：skill 在那里被日常使用和增补，
  本仓库定期镜像推送。同步用 `./sync_from_source.sh`（先 `--dry-run` 预览；
  它复制 skill/agent/docs 并做路径变量化，不自动 commit）。
- 治理铁律（表工具不移动、validation_cases 永久保留、S1-S9 迁移流程、
  r94 改码前 Git 备份等）见 `CLAUDE.md`。
- MULTI 原始代码（`r94/`、m150304.f95）与材料表数据**不在本仓库**，
  仓库只含知识层与工具脚本。两棵程序树的关系：MULTI-3D.2026.2 是超集发行包（含完整 2D/1D 栈，
  共享模块源码与 MULTI-2D.2026.3 逐字节一致），但 2D/1D 的扩展材料库只在 MULTI-2D.2026.3。

## 6. 版本

| 版本 | 日期 | 内容 |
|---|---|---|
| v1.0 | 2026-08-11 建成，2026-11-22 推送 | 10 个 skill（5 知识 + 3 工具 + 2 操作）+ agent 治理 + 8 份治理文档 + 表工具收编 |
| v1.1 | 2026-12-22（12-23 补充） | 扩展到 MULTI-3D.2026.2：+5 个 `multi-3d-*` skill（共 15 个）、陷阱库至 82 条、锚点机检脚本与 3D 锚点约定、修正按材料归组后的 validation_cases 路径、中文手册 PDF 入 docs/、`sync_from_source.sh`；`plot_3d_history.py` 出版图工具、`make_figs.py` 修复（单元数现算、两套 matplotlib 自检重启）；12-23：修正 `run_all_cases.sh`/`batch_migrate.py` 的 validation_cases 归组路径，触发测试 5/5 通过，5 个 3D skill 升 stable |
