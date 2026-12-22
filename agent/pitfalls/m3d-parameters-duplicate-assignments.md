---
title: "3D parameters.r 里 dtinit、dtfactor 各赋值两次：改前一行不生效"
category: 算例运行
severity: 警告（改了参数却没有效果）
first_seen: 2026-12-21
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - parameters
  - dtinit
  - dtfactor
  - 重复赋值
  - 时间步
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L111-L112
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L124-L125
---

# 3D parameters.r 里 dtinit、dtfactor 各赋值两次

## 错误信息 / 现象

改了 `parameters.r` 里的初始步长或步长增长系数，运行日志没有任何变化。例如把
`struct(param, <dtinit>, 10e-12)` 改成别的值，第一步的 dt 仍是 20 ps。

## 原因

`M3D_spherical_*` 的 `parameters.r` 中同一个成员被赋值两次（r94 结构成员后写覆盖先写）：

```
parameters.r:L111   struct(param, <dtinit>, 10e-12);
parameters.r:L112   struct(param, <dtinit>, 20e-12);      $-- 生效的是这一行
parameters.r:L124   struct(param, <dtfactor>, 1.2 );
parameters.r:L125   struct(param, <dtfactor>, 1.5 );      $-- 生效的是这一行
```
各算例情况不完全相同（例如部分 NIF 算例没有 `dtinit` 这两行，初始步长写在其 `newstate.r` 里）。
- 根因分类：源码行为（发行包里的调试残留）。

## 修复

1. 先查清楚有几次赋值：
```bash
grep -n '<dtinit>\|<dtfactor>' <算例>/parameters.r
```
2. 只改**最后一次**出现的赋值（或删掉多余的行）。
3. 核对：`output` 第一个 `compute()` 块的 `dt` 一行、`nextdt()` 块里步长的增长幅度。

## 锚点

- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L111-L112` — dtinit 两次赋值
- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L124-L125` — dtfactor 两次赋值
- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newstate.r:L89` — 初始步长取自 specs.param.dtinit
- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/nextdt.r:L52-L53` — dtfactor 限制每段步长增长

## 预防

- 改任何参数前先 `grep -n` 看该成员在文件里出现几次。
- `param.dtfactor`（每段步长最大增长倍数）与 `ctrl.dtfactor`（失败后的缩小因子，在 User.r）不是一回事。

## 延伸

- 对应 skill：`.claude/skills/multi-3d-architecture/knowledge/pitfalls.md`、`multi-3d-case-runner/recipes/customize_case.md`
- 中文手册：MULTI-3D_manual_zh.pdf §10

---

## 维护日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建 | claude |
