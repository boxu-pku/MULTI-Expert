---
title: "3D 算例没有 CLEAR 脚本：清理用 Manager2015 Clear 或 find，且不可恢复"
category: 算例运行
severity: 阻塞（误清则结果不可恢复）
first_seen: 2026-12-21
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - CLEAR
  - 清理
  - FILELIST
  - Manager2015
  - 算例运行
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/FILELIST:L1-L5
  - MULTI-3D.2026.2/r94/CaseManager-1.1/clear_case.r:L73-L82
---

# 3D 算例没有 CLEAR 脚本

## 错误信息 / 现象

- 在 M3D 算例目录里找不到 2D 算例都有的 `CLEAR`，想清理运行产物无从下手；
- 或者手工 `rm` 时误删了 `RESTART*`，本想续算结果从头重算。

## 原因

3D 发行包的算例只带五个文件（`FILELIST` 自己、`DEPENDENCES`、`RUN`、`*.r`、`cmp_r`），清理功能由
Manager2015 的 Case → Clear 提供：按 `FILELIST` 列出的文件打包暂存 → `rm *` → 解包回来。
命令行同样可用（不需要显示器，2026-12-21 实测）。
- 根因分类：本机特定（发行包的设计）。

**源码机制**：
```
clear_case.r:L80-L82   system("tar cf .A `cut -d\" \" -f1 FILELIST`");  system("rm *");  system("tar xf .A");
```

## 修复

### 形式 1：经 Manager（推荐）
```bash
export MULTI=$MULTI3D_ROOT
$MULTI3D_ROOT/work/Manager2015 CLEAR $MULTI3D_ROOT/cases/<算例>
```
存在 `ktag` 时会被拒绝（见 m3d-ktag-stale-blocks-manager）。

### 形式 2：没有 Manager 时
```bash
cd <算例目录>
find . -maxdepth 1 -type f ! -name '*.r' ! -name RUN ! -name FILELIST ! -name DEPENDENCES ! -name cmp_r -delete
```

### 形式 3：只想从头重算、保留可恢复性
先把要留的结果（`output*`、`B*`、`INFO.summary`、`cputime`）拷走，再执行上面的清理。

## 锚点

- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/FILELIST:L1-L5` — 会被保留的五个文件
- `MULTI-3D.2026.2/r94/CaseManager-1.1/clear_case.r:L73-L82` — Clear 的实际动作
- `MULTI-3D.2026.2/r94/CaseManager-1.1/clear_case.r:L21-L26` — ktag 检查

## 预防

- Clear 不可恢复：执行前确认结果已另存。
- 自建算例若有需要保留的输入（比如额外的表文件），先把文件名加进 `FILELIST`。
- 2D 侧的规则同样适用：`validation_cases/` 永远不要清理。

## 延伸

- 相关踩坑：`m3d-restart-chain-resume-semantics.md`、`m3d-ktag-stale-blocks-manager.md`
- 对应 skill：`.claude/skills/multi-3d-case-runner/knowledge/monitoring_restart.md`、`recipes/customize_case.md`
- 中文手册：MULTI-3D_manual_zh.pdf §11.3

---

## 维护日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建 | claude |
