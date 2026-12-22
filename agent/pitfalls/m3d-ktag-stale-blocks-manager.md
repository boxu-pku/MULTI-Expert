---
title: "Manager2015 报 Case is assumed to be runing（ktag 残留）：不能 Run 也不能 Clear"
category: 算例运行
severity: 阻塞（不能经 Manager 再次运行或清理）
first_seen: 2026-12-21
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - ktag
  - Manager2015
  - 残留
  - 进程
  - 算例运行
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/RUN:L10-L14
  - MULTI-3D.2026.2/r94/CaseManager-1.1/run_case.r:L18-L26
  - MULTI-3D.2026.2/r94/CaseManager-1.1/clear_case.r:L21-L26
---

# Manager2015 报 Case is assumed to be runing（ktag 残留）

## 错误信息 / 现象

```
ERROR in run_case()
Case <目录> is assumed to be runing
[file named "ktag" exists]
```
`Manager2015 RUN <算例>` 与 `CLEAR <算例>` 都会这样拒绝；直接 `./RUN` 则不检查，会造成两个进程同时写同一目录。

## 原因

- `ktag` 是“运行中”标志：RUN 启动前写入，`sh proceso` 在 multi3d 退出后删除；
- 当 `sh proceso` 自己被杀（连同子进程一起被批杀、终端关闭、机器重启）时没人来删，标志残留；
- 注意：只杀 `multi3d` 进程时 `proceso` 仍会执行 `rm ktag`——所以“没有 ktag”也不能证明算例正常结束（见 pkill-pattern-kills-other-case-runs）。
- 根因分类：源码行为（标志文件没有属主校验）。

**源码机制**：
```
run_case.r:L18-L19    ktag=case:"/ktag";  if(?stat(ktag)){
clear_case.r:L21-L22  ktag=case:"/ktag";  if(?stat(ktag)){
```

## 修复

1. 先确认确实没有进程在跑这个算例：
```bash
for p in $(pgrep -x multi3d); do echo "$p $(readlink /proc/$p/cwd)"; done
tail -3 <算例>/output
```
2. 没有进程 → 删除标志，再续算：
```bash
rm <算例>/ktag && cd <算例> && ./RUN
```

## 锚点

- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/RUN:L10-L14` — ktag 的写与删
- `MULTI-3D.2026.2/r94/CaseManager-1.1/run_case.r:L18-L26` — Run 前的 ktag 检查
- `MULTI-3D.2026.2/r94/CaseManager-1.1/clear_case.r:L21-L26` — Clear 前的 ktag 检查

## 预防

- 判断“是否在跑”用进程表，ktag 只是辅助。
- 复制算例目录时先删掉复制来的 `ktag`（否则新算例一上来就被 Manager 拒绝）。

## 延伸

- 相关踩坑：`pkill-pattern-kills-other-case-runs.md`、`pkill-cannot-kill-multi-by-name.md`
- 对应 skill：`.claude/skills/multi-3d-case-runner/knowledge/pitfalls.md`
- 中文手册：MULTI-3D_manual_zh.pdf §11.6

---

## 维护日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建 | claude |
