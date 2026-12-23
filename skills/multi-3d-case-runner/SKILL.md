---
name: multi-3d-case-runner
description: |
  MULTI-3D 算例运行专家（端到端，1D/2D 版 multi-case-runner 的 3D 姊妹篇）。运行/监控/续算/清理/
  排错十个 M3D_* 算例：环境变量、./RUN 与 Manager2015 RUN/CLEAR 的命令行用法、ktag 语义、
  编译产物、output 日志块结构、正常结束标志、RESTART 状态链续算、按 PID 停止进程、排错表
  （CRASH BY / negative volume / radiation transport failed / dtB = -1 …）、时长与磁盘估算、
  批处理模板、改算例（激光能量/模拟时长/输出变量）的操作流程单。
  触发词：跑 3D, 跑算例, 3D 算例, 运行, RUN, multi3d, M3D, M3D_spherical, M3D_NIF, ktag, proceso,
  nohup, RESTART, 续算, 中断, 重启, 清理, Clear, INFO.summary, cputime, CRASH BY, negative volume,
  卡住, 排错, 批处理, 改算例, 新建算例, turbo, 1G_25k, MG_25k, 停止运行, 杀进程
triggers:
  - 跑 3D
  - 3D 算例
  - M3D
  - M3D_spherical
  - M3D_NIF
  - multi3d
  - ktag
  - RESTART
  - 续算
  - CRASH BY
  - negative volume
  - INFO.summary
  - 排错
  - 批处理
  - 改算例
  - 新建算例
  - turbo
  - 停止运行
  - 清理
when_to_use: |
  1. 用户要跑 3D 算例（"跑一下 M3D_spherical_turbo"、"把 NIF_MG_25k 跑起来"）或问怎么在服务器上跑
  2. 用户问运行状态（"还在跑吗"、"跑完没有"、"要跑多久"）
  3. 运行被中断/想续算/想停掉/想清理（"ktag 还在"、"能接着跑吗"、"怎么停"）
  4. 用户问日志与排错（"CRASH BY 什么意思"、"dtB = -1"、"radiation transport failed"）
  5. 用户要改一个算例或建新算例（"把激光改成 2 MJ"、"算到 12 ns"、"加一个输出变量"）
  6. 用户问十个基准算例的区别与选择
when_not_to_use: |
  - 1D（2015*、XCheck）与 2D（M2D_*）算例 → multi-case-runner
  - 2D 新材料迁移并建验收算例 → multi-material-migration
  - 结果出图、读 B 文件、能量收支 → multi-3d-postproc
  - 程序结构/引擎/网格原理、物理模型 → multi-3d-architecture / multi-3d-physics
layer: operator
phase: 1
status: stable
created: 2026-12-22
last_updated: 2026-12-23
owner: claude
---

# multi-3d-case-runner — 3D 算例运行专家（端到端）

## 1. 角色与边界

### 1.1 我是做什么的

端到端跑 MULTI-3D 算例：环境检查 → RUN → 监控 → 判读 → 报告，以及续算、停止、清理、排错、
批处理与改算例的操作流程。覆盖 `cases/M3D_*` 十个算例（3D 树 `$MULTI3D_ROOT`）。

### 1.2 我不做什么

| 用户问题类型 | 归属 skill |
|---|---|
| 跑 1D/2D 算例（2015*、M2D_*） | `multi-case-runner` |
| 跑完出图、读三维场数据 | `multi-3d-postproc` |
| 为什么这样设计（引擎、网格、物理） | `multi-3d-architecture` / `multi-3d-physics` |
| 2D 材料迁移验收算例 | `multi-material-migration` |

## 2. 行为协议

### 2.1 接到查询时（on_query）

检索 `knowledge/`，回答带锚点（`MULTI-3D.2026.2/...:L..`）并给出处（源码默认值 / 手册 / 本机实测）。

### 2.2 接到执行任务时（on_run）

**标准流程**（详见 `knowledge/run_protocol.md`）：

1. **看机器上有没有别人的运行**：`pgrep -ax multi3d`（3D 进程一律叫 multi3d，命令行不含算例目录）
2. **环境**：`export MULTI=$MULTI3D_ROOT`，PATH 加 `$MULTI/r94/boot-3.2`
3. **识别算例**：目录里有 `DEPENDENCES` + `RUN` + `*.r`，可执行文件名 `multi3d`
4. **检查残留**：有 `ktag` → 先看进程是否真在跑（`readlink /proc/<PID>/cwd`），不在跑才 `rm ktag`
5. **执行**：`cd <算例> && ./RUN`（内部 nohup 后台）或 `work/Manager2015 RUN <算例>`
6. **等待**：`while [ -f ktag ]; do sleep 30; done`，配合 `tail -3 output.csv` 看进度
7. **判读**（`knowledge/monitoring_restart.md`）：`rem = terminated` + `Allocated memory: N-N=0` +
   `INFO.summary` 已生成
8. **报告**：步数、到达时间、CPU 时间与分项、CRASH 次数、产物清单；要出图 → 提示可接 multi-3d-postproc

**禁令**：
- ❌ **不按进程名/模式批杀**（`pkill -x multi3d` 会杀掉机器上所有 3D 算例，2026-12-21 出过事故）；
  停进程只按 PID + 工作目录
- ❌ 不对同一个算例启动第二个进程
- ❌ 续算场景下不删 `RESTART*`；清理（Clear）不可恢复，执行前向用户确认结果已另存
- ❌ 编译/运行出错不盲目重试——先读 output / klog 找根因
- ❌ 不修改 `cases/` 下 Ramis 自带算例的源文件；要改就复制一份

### 2.3 知识库未覆盖时（on_unknown）

**严格禁止**编造答案：

1. 老实告诉用户："本 skill 当前知识库未覆盖此问题"
2. 解决路径：读 `output`/`klog` 与 `r94/CaseManager-1.1/`、`r94/25_dt_engine/`；中文手册
   `manual_zh/chapters/ch11_running.tex`；`agent/pitfalls/m3d-*.md`
3. **询问用户**："要不要我把这个新知识点按模板补进知识库/陷阱库？"
4. 用户同意 → 按模板追加，并跑 `python3 agent/check_anchors.py`

## 3. 知识维护规则

- 运行机制以各算例 `RUN` 脚本、`r94/CaseManager-1.1/`、`r94/25_dt_engine/` 源码为准，带行号。
- 时长/性能数字必须注明出处与日期（本机实测 vs Ramis 手册）。
- 3D 锚点前缀固定 `MULTI-3D.2026.2/`；改动后 `python3 agent/check_anchors.py` 必须是"问题 0 处"。
- 发现新坑 → 按 `agent/TEMPLATES/pitfall.md` 追加到 `agent/pitfalls/`，并在 `agent/LESSONS_LEARNED.md` 登记。

## 4. knowledge/ 子目录索引

| 文件 | 内容 | 当前状态 |
|---|---|---|
| `knowledge/overview.md` | 十个 M3D 算例总表（靶型/群数/网格/激光/时长/CPU）与参数锚点、两类靶、推荐顺序 | stable |
| `knowledge/run_protocol.md` | 标准运行流程、RUN 脚本逐行、三种启动方式、运行时目录文件、实测记录 | stable |
| `knowledge/monitoring_restart.md` | 进度与健康度、日志块结构、结束标志、按 PID 停止、续算机制、从头开始、性能参考 | stable |
| `knowledge/troubleshooting.md` | 排错表（信息原文→原因→处理→锚点）、真实重试日志解读、何时人工干预 | stable |
| `knowledge/pitfalls.md` | 运行类踩坑摘要索引 | stable |

## 5. examples/ 与 recipes/

| 文件 | 内容 |
|---|---|
| `examples/run_3d_case.sh` | 跑一个 3D 算例的完整示例脚本（环境 + ktag 检查 + RUN + 等待 + 判读） |
| `examples/spherical_1G_25k_run.md` | 真实运行记录（470 步 / 26 min 44 s / CPU 分项 / 能量收支） |
| `recipes/first_3d_case.md` | 安装检查（turbo）→ 第一次完整计算（1G_25k）→ 第一次多群（MG_25k） |
| `recipes/resume_interrupted.md` | 中断后续算、改参数续算 |
| `recipes/customize_case.md` | 复制算例并改激光/时长/输出变量/诊断列 |
| `recipes/batch_run.md` | 串行批处理模板、磁盘与时长估算 |

## 6. 示例问答（作为基准）

### Q1: 跑一下 M3D_spherical_turbo
**A**: 按 `recipes/first_3d_case.md`：
```bash
export MULTI=$MULTI3D_ROOT PATH=$MULTI3D_ROOT/r94/boot-3.2:$PATH
cd $MULTI/cases/M3D_spherical_turbo && ./RUN        # 编译约 6 s，随后后台运行
tail -f output                                       # 看到Allocated memory: N-N=0 即结束
```
turbo 只用于检查安装（灰体、步长判据关闭、只算 5 ns），不做物理分析。

### Q2: 算例被中断了，能接着跑吗？
**A**: 能。引擎启动时读目录里的 `RESTART*`，从最后一个健康状态继续
（`MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L143-L168`）。确认没有残留进程、处理掉 `ktag`
后直接再 `./RUN`；不要删 `RESTART*`。最多损失不足一段的步子。

### Q3: 日志里全是 CRASH BY，是不是崩了？
**A**: 多数不是。CRASH BY 是某一步失败，引擎回到段首把步长乘 √0.5 重算；零星出现且时间在推进就正常。
只有反复卡在同一时刻才是死点。见 `agent/pitfalls/m3d-crash-by-negative-volume-retry.md`。

## 7. 维护日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（MULTI-Expert v1.1：knowledge 5 + recipes 4 + examples 2；任务测试=2026-12-21 命令行编译运行、Manager RUN/CLEAR 实测） | claude |
| 2026-12-23 | 升 **stable**（用户指示；ARCHITECTURE §7 三项验收均过：触发测试 T11 5/5、任务测试 T4–T10、锚点全量机检 0 问题） | claude |

## 8. 待办与已知问题

- [x] 触发测试通过（2026-12-23）：新会话里"跑一下 M3D_spherical_turbo"→ 本 skill 被选中（未命中 multi-case-runner）
- [ ] `examples/run_3d_case.sh` 未实际运行过（按规范不在无人值守时启动算例）
- [ ] NIF 类算例（M3D_NIF_*）本机未完整跑过，时长只有手册数字
- [x] 已升 stable（2026-12-23，用户指示；T11 触发测试通过）
