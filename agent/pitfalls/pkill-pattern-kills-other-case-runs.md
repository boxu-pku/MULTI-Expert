---
title: 按进程名/模式批杀 multi 进程，误杀其它算例的正式运行（3D 进程一律叫 multi3d）
category: 算例运行
severity: fatal（被误杀的运行立即终止；可续算但白丢机时）
first_seen: 2026-12-21
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - pkill
  - kill
  - multi3d
  - 误杀
  - 进程
  - ktag
  - 续算
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/RUN:L8-L14
  - MULTI-3D.2026.2/r94/CaseManager-1.1/run_case.r:L18-L26
---

# 按进程名/模式批杀 multi 进程，误杀其它算例的正式运行

## 错误信息 / 现象

### 形式 1：停止自己的测试进程，别的算例跟着停了
在别的目录（如 /tmp 的副本）测试命令行运行，为了收尾执行了
`pkill -x multi3d` 或 `pkill -f "...|multi3d"`；命令返回成功。随后发现用户正式算例的
`output` 不再增长，算例目录里的 `cputime` 只有一行：

```
Terminated
```

### 形式 2：没有 ktag 不等于正常结束
被杀的算例目录里**不一定**残留 `ktag`：`sh proceso` 在 multi3d 退出后仍会执行
`rm ktag`。只凭“ktag 不在了”会把一次被终止的运行误判为跑完（正常跑完应有
`rem = terminated` 与 `Allocated memory: N-N=0`）。

**实例（2026-12-21）**：一条 `pkill -x multi3d` 把正在运行的
`cases/M3D_spherical_MG_130k` 终止在第 46 步（t = 0.52 ns / 10 ns），约 22 小时后才被发现。

## 原因

- RUN 脚本把可执行文件固定命名为 `multi3d`，实际进程是 `/usr/bin/time multi3d` 与
  `multi3d`，**命令行里没有算例目录名**——按名字或模式匹配无法区分是哪个算例。
- 根因分类：用户操作错（批杀）+ 工具设计（进程名不带算例标识）。

**源码机制**：
```
RUN:L8    x.2.build multi3d
RUN:L12   /usr/bin/time multi3d>>output 2>>cputime;rm ktag
```

## 修复

1. 确认现状（进程、状态链、日志尾）：
```bash
pgrep -ax multi3d; ls <算例>/RESTART*; tail -3 <算例>/output
```
2. 续算（状态链是原子写入的，最多损失不足一段的步子）：
```bash
cd <算例> && ./RUN        # 引擎从最新的健康状态接上，日志与 output.csv 追加
```

## 正确的停止方法（按 PID + 工作目录）

```bash
# 列出每个 multi3d 的 PID 与它所在的算例目录
for p in $(pgrep -x multi3d); do echo "$p $(readlink /proc/$p/cwd)"; done
kill <属于目标算例目录的 PID>        # 只杀这一个
# 核验：ps -p <PID> 无输出；tail -1 <算例>/output.csv 不再变化
```
图形界面下 Manager2015 的 File → Processes 也能列出进程。

## 锚点

- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/RUN:L8-L14` — 可执行文件命名、proceso、ktag 的写与删
- `MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L143-L168` — get_state：有 RESTART 就续算
- `MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L180-L198` — push_state：先写 k_temporal 再复制的原子写

## 预防

- 跑任何测试之前先 `pgrep -ax multi3d`，看机器上有没有别人的运行；测试进程记下自己的 PID，只杀自己记下的。
- 判断算例是否在跑以进程表为准，不以 ktag 快照为准。
- 2D（`multi2d`/`a.out`）、1D（`multi`）同理。

## 延伸

- 相关踩坑（反面问题：按目录名杀不到进程）：`pkill-cannot-kill-multi-by-name.md`
- 对应 skill：`.claude/skills/multi-3d-case-runner/knowledge/pitfalls.md`
- 中文手册：MULTI-3D_manual_zh.pdf §11.3

---

## 维护日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（源自 2026-12-21 误杀事故复盘） | claude |
