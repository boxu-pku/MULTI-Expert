---
title: "3D 出厂的 dtmax 表是退化表：nextdt 的 dtA 恒为 1e+18，等于不限制步长"
category: 算例运行
severity: 警告（想限制步长却没生效）
first_seen: 2026-12-21
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 时间步
  - dtmax
  - nextdt
  - parameters
  - 插值
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L118
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/nextdt.r:L27-L28
---

# 3D 出厂的 dtmax 表是退化表：nextdt 的 dtA 恒为 1e+18

## 错误信息 / 现象

`output` 里每段的 `nextdt()` 块：
```
      dtA              = 1e+18
```
无论模拟到什么时刻都是这个值——步长表没有起作用。

## 原因

- 出厂值 `dtmax = [0:0, (25:25)*1e-12]` 是“时间表 + 步长表”两个等长向量，但**两个时间点都是 0**；
- `nextdt` 对时间做线性插值，越界时返回默认值 `1e18`，于是任何 t > 0 都拿到 1e18。
- 结果：步长只受另一条判据（鬼能量占比 dtghost）与失败重试约束。
- 根因分类：源码行为（出厂参数是占位符）。

**源码机制**：
```
parameters.r:L118   struct(param, <dtmax>, [0:0, (25:25)*1e-12]);
nextdt.r:L27-L28    dtmax = specs.param.dtmax;
                    dtA   = algorithm_interpola_lin1d(dtmax#1, dtmax#2,time,1e18);
```

## 修复

要真正限制步长，写成有意义的时间表（两个向量等长、时间递增）。以下结果已用 r94 实测
（临时小程序调用 `algorithm_interpola_lin1d`，2026-12-22）：

全程不超过 20 ps（10 ns 之后越界，退回默认值 1e18）：
```r94
    struct(param, <dtmax>, [0:1e-8, (20e-12:20e-12)]);      $-- t<=10ns: 20 ps
```

前 2 ns 上限 20 ps，之后**线性放宽**到 10 ns 时的 50 ps（插值是线性的，不是阶跃）：
```r94
    struct(param, <dtmax>, [0:2e-9:1e-8, 20e-12:20e-12:50e-12]);
    $-- 实测: t=2 ns -> 20 ps;  t=6 ns -> 35 ps;  t=10 ns -> 50 ps;  t>10 ns -> 1e18
```

改后看日志的 `dtA` 一行是否变成预期的数。

## 锚点

- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L118` — 退化表
- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/nextdt.r:L27-L28` — 查表与越界默认值
- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/nextdt.r:L48-L61` — 另一条判据与取小

## 预防

- 改 `dtmax` 后必须对照 `output` 的 `dtA`；`1e+18` 就是“没生效”。
- 注意 `dtmax`（表）与 `param.dtfactor`（每段步长最大增长倍数）、`ctrl.dtfactor`
  （失败缩小因子）是三个不同的东西。

## 延伸

- 对应 skill：`.claude/skills/multi-3d-architecture/knowledge/dt_engine.md`
- 中文手册：MULTI-3D_manual_zh.pdf §9.5、§10.1

---

## 维护日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建 | claude |
