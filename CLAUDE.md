# MULTI-Expert — CLAUDE.md

> 与 `AGENTS.md` 同内容，供以 AGENTS.md 为入口的 agent 客户端使用。
> 本仓库是 `$MULTI_ROOT`（源项目 `MULTI-2D.2026.3`）skill 系统的发行镜像；
> 真身在 `skills/`，`.claude/skills`、`.zcode/skills`、`.agents/skills`
> 是挂载链接。v1.1 起同时覆盖 `$MULTI3D_ROOT`（MULTI-3D.2026.2）。
> 路径变量约定见 `multi_env.sh`；从源项目同步用 `./sync_from_source.sh`。

## MULTI Skill 系统

本项目包含 **15 个专门 skill**（8 知识 + 4 工具 + 3 操作），位于 `.claude/skills/`
（其中 5 个 `multi-3d-*` 服务于另一棵程序树 `$MULTI3D_ROOT`，v1.1 新增，状态 stable（2026-12-23 升级）；
那棵树里用 `.claude/.zcode/.agents/skills` 软链挂载同一套 skill）。
（ZCode 用户经 `.zcode/skills/` 软链发现，同一实体）。
架构定义见 `agent/ARCHITECTURE.md`，项目状态见 `agent/PROJECT_PLAN.md`。

| Skill | 层 | 职责 | 典型触发 |
|---|---|---|---|
| `multi-architecture` | 知识 | r94 模块体系、编译链、2D 核心模块、GUI | "模块怎么组织的"、"x.2.build 做了什么" |
| `multi-eos-format` | 知识 | IEOS/mgo/sgo 字节级格式、单位换算、电子/离子拆分 | "这个 IEOS 文件格式对不对"、"head line size != 60" |
| `multi-opacity` | 知识 | 单群/多群输运模型、freepath/opafun、四个不透明度数据源 | "多群不透明度怎么用"、"opc 表是什么" |
| `multi-1d-ife` | 知识 | m150304.f95 输入卡、六表加载、群结构推导、fort.10 输出 | "eeos_file 怎么填"、"群数怎么来的" |
| `multi-materials-db` | 知识 | 77 种材料总账（分类/位置/网格/验收状态） | "MULTI 有哪些材料可用"、"Ta 有多少群" |
| `multi-table-tools` | 工具 | 表验证/修复/转换/拆分（包装 work/eos_opacity_tools/） | "验证这个文件"、"修 CRLF"、"拆分 EOS 表" |
| `multi-visualize` | 工具 | 1D 标准出图 v1.0（9 张；实体在 MULTI1Dvisual utils/standard_visuals，旧入口薄壳；frozen）+验收剖面；2D mpp22 入口 | "画密度热图"、"看 TiCheck 结果"、"出标准图" |
| `multi-material-migration` | 操作 | 新材料端到端迁移（S1-S9 + 子 agent 验收 + 人工确认） | "帮我加一种新材料 Ta" |
| `multi-case-runner` | 操作 | 跑 1D/2D 算例（RUN/ktag/output 判读） | "跑一下 TiCheck"、"跑 2015CPC" |
| `multi-prl-figure` | 工具 | 出版级曲线图（IM_tool PRL 配方 15/12/10.5、仅左下刻度、图例进空白区、英文标签、激光线性折线+总能角标） | "出出版图"、"汇总图美化"、"PRL 风格" |
| `multi-3d-architecture` | 知识 | MULTI-3D 模块清单、算例文件与 state/thermo/ctrl、时间步进引擎（段/重试/RESTART 续算）、网格与对称块、ALE | "3D 有哪些模块"、"一段是多少步"、"为什么只算 1/48" |
| `multi-3d-physics` | 知识 | 3D 一步的物理：激光光束与射线追踪、多群 Sn 辐射输运（ng/ngflag）、热传导限流、SSI 与鬼能量、流体子循环 | "ngflag 是什么"、"激光光束怎么定义"、"鬼能量" |
| `multi-3d-materials` | 知识 | 3D 的声明式 material()、MPQEOS 物态表、SNOP 不透明度表、表生成（26_EOSOPA）、加新材料 | "3D 腔壁是什么材料"、"opa 表多少群"、"给 3D 加材料" |
| `multi-3d-postproc` | 工具 | 3D 输出文件、r94A 二进制读取（tools/r94io.py）、mpp26/rgl4view GUI、M3DPPS、Python 分析配方 | "B 文件怎么读"、"3D 结果怎么画"、"拼成整靶" |
| `multi-3d-case-runner` | 操作 | 跑/监控/续算/清理/排错 3D 算例（M3D_*），批处理，改算例流程单 | "跑一下 M3D_spherical_turbo"、"续算"、"CRASH BY" |

### 调用规则

- 用户提问时，**优先**匹配最相关的 skill 而不是从主上下文回答
- 跨领域问题可以串多个 skill（由主 agent 编排；skill 之间不直接互调）
- 不知道答案时**老实说**，建议把新知识点补进对应 skill 的 knowledge/ 或 `agent/pitfalls/`
- **MULTI-3D.2026.2（3D）的问题一律走 `multi-3d-*`**；2D/1D 的 skill 只在涉及两套程序共用的基础设施
  （r94 语言、编译链、.s96_base）时才回答 3D 树里的问题
- 机器上可能有用户的长算例在跑：任何 kill/pkill 之前先 `pgrep -ax 'multi|multi2d|multi3d'`，
  **只按 PID + /proc/PID/cwd 停进程，禁止按进程名或模式批杀**（2026-12-21 误杀事故）

### 典型协作链

- "这个 IEOS 文件格式对不对" → `multi-eos-format` → `multi-table-tools`（跑验证）
- "帮我加一种新材料" → `multi-material-migration`（内部引用 tools/runner/visualize 的约定）
- "跑一下 TiCheck 并出图" → `multi-case-runner` → `multi-visualize`
- "跑完报 head line size != 60" → `multi-eos-format`（原因）→ `multi-table-tools`（修复）
- "3D 有哪些模块 / 网格为什么只算 1/48" → `multi-3d-architecture`
- "ngflag 是什么 / 鬼能量怎么来的" → `multi-3d-physics`（算法）→ `multi-3d-materials`（群结构来自表）
- "3D 腔壁是什么材料 / 怎么给 3D 加材料" → `multi-3d-materials`
- "跑一下 M3D_spherical_turbo 并出图" → `multi-3d-case-runner`（跑）→ `multi-3d-postproc`（出图）
- "B 文件怎么读 / 拼成整靶" → `multi-3d-postproc`（数据）→ `multi-prl-figure`（出版级风格）

## 一手治理文档（知识源，优先级最高，位于 `docs/`；中文手册 PDF 也在 `docs/`）

| 文档 | 内容 |
|---|---|
| `MULTI-2D_梳理文档.md` | 软件总体架构（模块/编译链/算例/运行） |
| `MULTI-2D_材料库迁移指南.md` | 数据格式规范、消费路径、资源分级、操作手册、物理注意事项 |
| `材料迁移验证规范.md` | 迁移 S1-S9 流程、验收标准、子 agent 提示词、人工确认闸门 |
| `MULTI-2D_材料库清单.md` | 材料总账与验收记录 |
| `Multi_BACK_材料不透明度映射表.md` | Multi_BACK 187+9 条材料的不透明度映射 |
| `agent/pitfalls/` | 陷阱库（82 条，持续增补；MULTI-3D 的以 `m3d-` 开头） |
| `agent/incidents/` | 事件复盘 |
| `agent/check_anchors.py` | 锚点机检脚本（改 skill 后必跑，标准"问题 0 处"） |
| `MULTI_Skill_规划文档.md` | skill 体系规划与交接（§10 为 v1.1 的 3D 扩展） |
| `$MULTI3D_ROOT/manual_zh/` | MULTI-3D 中文使用手册（3D skill 的文档锚点来源） |

## 铁律（违反会破坏既有工作）

1. **不要移动** `work/eos_opacity_tools/` 的实体文件（路径被脚本与文档写死）
2. `validation_cases/` 全部产物**永久保留**，禁止执行其中的 CLEAR、禁止删除
3. 新材料迁移必须走 S1-S9 + 子 agent 独立验收 + 用户人工确认，
   机器 ACCEPT 不等于"完全迁移 ✅"
4. 任何表文件修改后必跑 `check_multi_file.py`；给 1D 用的再验 type 串兼容性
5. 运行算例前确认环境：`export MULTI=<本目录>` + PATH 含 `r94/boot-3.2`
   （3D 算例：`export MULTI=$MULTI3D_ROOT`，可执行文件 `multi3d`）
6. **EOS 格式转换一律用 EOS-tools**（`$MULTI_LIBS/EOS_converter_xubo/EOS-tools`，
   用户指定唯一信任工具）；FEOS 项目自带 `feos2multi.py`/`feos2r94.py` 有
   布局+能量单位双 bug，禁用（唯一例外：2D 单温总表无 EOS-tools 路径，
   用 feos2r94 后必须按 `agent/pitfalls/feos-converter-layout-energyunit.md`
   做两步修复）
7. **【死命令 2026-09-10】动 MULTI 原始代码（`r94/` 下任何源码，含
   m150304.f95）之前必须先 Git 备份**：`r94/` 已是 git 仓库，基线 commit
   `dbd117a`；改码前先 `git -C r94 status` 确认干净（脏则先提交），修改
   按逻辑分块 commit 并写明改动点，验收不过 `git checkout` 回滚。
   tables/ 大体积数据不入库（.gitignore），磁盘照常保留
8. **【2026-12-21 事故】停 MULTI 进程只按 PID + `/proc/<PID>/cwd`**：可执行文件名不含算例信息
   （1D `multi`、2D `multi2d`/`a.out`、3D `multi3d`），`pkill -x multi3d` 之类会杀掉机器上
   所有同类算例；动手跑测试前先 `pgrep`
9. **MULTI-3D.2026.2 树是只读知识源**：不改它的 `r94/` 源码与 Ramis 自带的 `cases/M3D_*`
   （要改就复制算例）；不在用户未要求时启动 3D 算例；续算场景不删 `RESTART*`
10. **改了 skill / 治理文档 / 目录约定之后必跑 `python3 agent/check_anchors.py`**，输出"问题 0 处"
    才算完成；指到 3D 树的锚点一律带 `MULTI-3D.2026.2/` 前缀

## 项目状态

当前进度见 `agent/PROJECT_PLAN.md`。用户问"做到哪了"或"下一步是什么"时，先读它。
