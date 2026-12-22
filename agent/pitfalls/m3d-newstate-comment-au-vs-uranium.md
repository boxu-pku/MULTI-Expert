---
title: "3D newstate.r 注释写腔壁是 Au，实际材料表第 5 项是 U（铀）"
category: 算例运行
severity: 警告（能跑，但按注释理解物理设置会错）
first_seen: 2026-12-21
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 材料
  - 注释
  - Au
  - U
  - 腔壁
  - newstate
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newstate.r:L120-L132
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newstate.r:L175-L176
---

# 3D newstate.r 注释写腔壁是 Au，实际材料表第 5 项是 U

## 错误信息 / 现象

`newstate.r` 的区域注释：
```
$   = 5       hohlraum walls (Au)
```
但同一个文件里建状态时：
```
   state.mat   = [material("DT"), material("HDC"),
                  material("He"), material("U"), material("W")];
```
十个 M3D 算例全部如此：腔壁是**铀**，密度 19.05 g/cm³ 也是铀的。`material.r` 里定义了 Au
（zfactor 0.5），但没有被任何算例使用。运行日志可以印证：
```
   eos_material() --------------------------------
      loaded table U.eos.data
      zfactor = 0.25
```

## 原因

- 注释是早期版本（金腔）留下的，材料表后来换成了铀腔而注释没有同步。
- 根因分类：文档过时（源码注释）。

## 修复

不需要改代码。确认材料以这两处为准：

```bash
grep -n 'state.mat' <算例>/newstate.r
grep -n 'loaded table' <算例>/output
```
做物理分析（辐射温度、腔壁烧蚀、X 射线转换）时按 U 的物态方程与不透明度表理解。

## 锚点

- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newstate.r:L120-L132` — 注释与区域密度
- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newstate.r:L175-L176` — 实际材料列表
- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L68-L81` — U 的材料定义（zfactor 0.25）

## 预防

- 源码 > 注释（与既有教训 L-003 一致）：材料、单位这类关键设置一律看赋值语句和运行日志。
- 把 Au 当腔壁写进论文/报告前，先看日志里的 `loaded table`。

## 延伸

- 对应 skill：`.claude/skills/multi-3d-materials/knowledge/pitfalls.md`、`multi-3d-architecture/knowledge/case_anatomy.md`
- 中文手册：MULTI-3D_manual_zh.pdf §4.7

---

## 维护日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建 | claude |
