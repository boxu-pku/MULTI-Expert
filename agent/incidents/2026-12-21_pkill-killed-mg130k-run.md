# 事件复盘：AI 的 pkill 误杀用户正在运行的 M3D_spherical_MG_130k

**日期**：2026-12-21 12:54 事故发生 → 当天未被察觉（且被误报）→ 2026-12-22 11:17 发现并复盘
**状态**：已定位、已制定预防措施；**2026-12-22 13:06 经用户同意已续算**（见 §5）
**浓缩档案**：`agent/pitfalls/pkill-pattern-kills-other-case-runs.md`（本文是其完整复盘）
**来源会话**：MULTI-3D 中文手册编写会话（sess_6df87216），依据命令记录与算例目录现场还原

---

## 1. 经过（时间线）

| 时间 | 事件 |
|---|---|
| 2026-12-21 约 11:40 | 用户启动 `cases/M3D_spherical_MG_130k`（20 群、13 万单元，预计十几小时） |
| 11:48 / 12:07 / 12:29 / 12:49 | RESTART1–4 依次写盘（每段 10 步，约 20 分钟一段） |
| 约 11:40–12:10 | AI 在为用户编写中文手册，调研子代理读该目录，把"ktag 存在、cputime 为空、日志无结束行"判为"**被中断的运行**"——实际它正在正常运行 |
| 约 12:50–12:55 | AI 在 `/tmp/m3d_cli_test` 测试命令行运行方式（`Manager2015 RUN <临时副本>`），为清理**自己的测试进程**先后执行了 `pkill -f "/tmp/m3d_cli_test\|multi3d"` 与 `pkill -x multi3d` |
| **12:54** | 用户的 `multi3d` 进程被 SIGTERM 终止；`sh proceso` 继续执行 `rm ktag`；`cputime` 留下一行 `Terminated`。运行停在第 46 步、t = 5.23e-10 s（0.52 ns / 10 ns） |
| 当天汇报 | AI 写道："cases/M3D_spherical_MG_130k 目前停在第 31 步，留着 ktag 和 RESTART0–3，直接再 ./RUN 会自动接上"——沿用子代理的错误判断，没有核对进程表 |
| 2026-12-22 11:17 | 升级 MULTI-Expert 时核对现场：ktag 不存在、RESTART1–4、cputime = `Terminated`，时间与 AI 的 pkill 吻合，确认是误杀 |

## 2. 根因

1. **直接原因**：按进程名/模式批杀。所有 3D 算例的可执行文件都叫 `multi3d`，命令行不含算例目录名，
   `pkill -x multi3d` 无法区分"AI 的测试进程"与"用户的正式运行"。
2. **深层原因**：
   - 动手测试前没有先 `pgrep` 看机器上有没有别人的运行；
   - 没有记下并只杀自己启动的 PID；
   - 汇报用户算例状态时凭文件快照推断，没有以进程表和文件时间戳为准。

## 3. 影响

- 运行停在第 46 步，约 22 小时无人续跑（到 2026-12-22 发现为止）。
- **数据无损**：引擎的状态链是先写 `k_temporal` 再复制的，RESTART1–4 完整；在算例目录 `./RUN` 即从
  RESTART4（第 40 步的段首）续算，最多损失不足一段的步子。
- 当天的汇报有一处错误陈述（"停在第 31 步、ktag 残留"），已于 2026-12-22 向用户更正。

## 4. 处置与预防（已落地）

| 措施 | 位置 |
|---|---|
| 停进程只按 PID + `/proc/<PID>/cwd`，先 `pgrep -ax multi3d` 看全局 | `agent/pitfalls/pkill-pattern-kills-other-case-runs.md`；`.claude/skills/multi-3d-case-runner/SKILL.md` §2.2 禁令 |
| 判断"是否在跑"以进程表为准，ktag 只是辅助（只杀 multi3d 时 proceso 仍会删 ktag） | `agent/pitfalls/m3d-ktag-stale-blocks-manager.md` |
| 方法论教训登记 | `agent/LESSONS_LEARNED.md` L-015；决策 `agent/PROJECT_PLAN.md` D-010 |
| AI 自身的长期记忆（测试前先 pgrep、只杀自己的 PID、状态以进程表为准） | AI 记忆库 `never-broad-pkill-user-runs` |

## 5. 续算记录（2026-12-22）

用户决定续算。按 `multi-3d-case-runner/recipes/resume_interrupted.md` 执行：

| 项目 | 实况 |
|---|---|
| 启动前检查 | 无 `multi3d` 进程；`ktag` 不存在；`RESTART1`–4 在，`RESTART4` 为 step 40、t = 4.79133e-10、ntry = 1（健康） |
| 启动 | 2026-12-22 13:06:05，`setsid --fork sh -c './RUN > klog 2> klog2'`（独立会话，脱离调用方的进程组）；PID 2076840，CPU 99.9% |
| 接续证据 | 新段首 `compute()` 的 `time = 4.79133e-10`、`segflag = 1`；首个记录步 `step = 41`；日志里 `3D cells`、`materials =` 初始化块计数不变（未从头算） |
| 日志 | `output`、`output.csv`、`cputime` 均为追加；`cputime` 里旧的 `Terminated` 一行之后会出现新的 time 报告 |

停止该运行只能按 PID：`kill 2076840`（先 `readlink /proc/2076840/cwd` 确认仍是本算例目录）。

**结果**：续算于 2026-12-22 15:35:07 正常跑完（第 500 步、10.07 ns；全程 18 次 CRASH BY 均为负体积、被引擎消化；
3.5 MJ 脉冲，吸收率 0.989，末态内能 2.068 MJ / 动能 0.303 MJ）。被误杀造成的实际损失是约 22 小时的墙上时间
（12-21 12:54 → 12-22 13:06）加被杀前已算完的第 41–46 步重算；计算结果本身无损。
后处理图在 `$MULTI3D_ROOT/postproc/M3D_spherical_MG_130k/`。
---

## 维护日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（复盘） | claude |
| 2026-12-22 | §5 补续算结果（正常跑完，损失量化） | claude |
