---
title: "turbo 算例关闭了步长判据且只是灰体：只适合检查安装，不能用于物理分析，也不保证“快”"
category: 算例运行
severity: 警告（误用会得到无意义的物理结果；时长预期也会落空）
first_seen: 2026-12-21
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - turbo
  - dtghost
  - 灰体
  - 机时
  - 算例选择
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_turbo/parameters.r:L86-L87
  - MULTI-3D.2026.2/cases/M3D_spherical_turbo/parameters.r:L105
  - MULTI-3D.2026.2/cases/M3D_spherical_turbo/parameters.r:L131
---

# turbo 算例关闭了步长判据且只是灰体

## 错误信息 / 现象

- 用 `M3D_*_turbo` 的结果做物理讨论（内爆时间、辐射温度、压缩度）；
- 以为“turbo = 几十秒”：Ramis 手册给的是 54.92 s（NIF）与 120.75 s（球形），
  但在普通工作站上并不快——实测 25k 单元约 3 s/步（见下）。

## 原因

turbo 相对同网格的正式算例只改了三处（`diff cases/M3D_spherical_turbo/parameters.r cases/M3D_spherical_MG_25k/parameters.r`）：

```
parameters.r:L86-L87    ng = 1,  ngflag = 0          $-- 灰体（单群）
parameters.r:L105       dtghost = 4                 $-- NIF_turbo 为 1e12：鬼能量步长判据形同关闭
parameters.r:L131       times  = 0 ... 5 ns         $-- 只算到一半（正式算例 10 ns）
```

- 步长只受失败重试约束，粗大的步长 + 单群辐射 → 结果没有定量意义；
- 每步成本与同网格的灰体正式算例相同（辐射约占七成），所以并不比 1G 算例快多少。
- 根因分类：用户操作错（误用）+ 预期管理。

## 修复

- 安装检查/流程演练：用 turbo；
- 物理分析：至少用 `M3D_spherical_1G_25k`（灰体）或 `M3D_*_MG_25k`（20 群）；
- 时长预期按实测估算（2026-12-21，本机普通工作站，单线程）：

| 算例 | 规模 | 实测 |
|---|---|---|
| `M3D_spherical_turbo` | 24178 单元，灰体 | 75 s 跑 20 步（约 3 s/步） |
| `M3D_spherical_1G_25k` | 24178 单元，灰体 | 470 步 26 min 44 s，CPU 1592 s（约 3.4 s/步） |

  每步耗时近似与单元数成正比、20 群约为灰体的 2–3 倍；本机约为手册数字的 2 倍以上。

## 锚点

- `MULTI-3D.2026.2/cases/M3D_spherical_turbo/parameters.r:L86-L87` — 灰体
- `MULTI-3D.2026.2/cases/M3D_spherical_turbo/parameters.r:L105` — dtghost 关闭判据
- `MULTI-3D.2026.2/cases/M3D_spherical_turbo/parameters.r:L131` — 只算 5 ns
- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/nextdt.r:L48-L54` — dtghost 如何控制步长

## 预防

- 跑之前看算例名：`turbo` = 检查用；`1G` = 灰体；`MG` = 20 群；`25k/60k/130k/140k/316k` = 单元数。
- 向用户报告时长时用“每步实测 × 预计步数”，并说明依据。

## 延伸

- 对应 skill：`.claude/skills/multi-3d-case-runner/knowledge/overview.md`、`recipes/first_3d_case.md`
- 中文手册：MULTI-3D_manual_zh.pdf §9.5、§13.3

---

## 维护日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建 | claude |
