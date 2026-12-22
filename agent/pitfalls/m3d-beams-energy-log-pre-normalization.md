---
title: 3D 日志里 beams_hybrid() 打印的 energy 不是实际驱动能量（归一前的脉冲能量）
category: 算例运行
severity: 警告（能跑，但按日志值做物理分析会错）
first_seen: 2026-12-21
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 激光
  - 能量
  - 日志
  - beams_hybrid
  - 归一
  - output
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/beams_hybrid.r:L34-L36
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/beams_hybrid.r:L115-L119
---

# 3D 日志里 beams_hybrid() 打印的 energy 不是实际驱动能量

## 错误信息 / 现象

### 形式 1：球形腔算例
`output` 开头：
```
   beams_hybrid() --------------------------------
      congiguration    = hybrid
      energy           = 2.0501 MJ
```
而该算例实际使用的驱动能量是 3.0 MJ（25k/1G/turbo）或 3.5 MJ（60k/130k/hybrid）。

### 形式 2：NIF 算例
`beams_NIF()` 打印 2.05 MJ，恰好等于实际值——因为 NIF 算例就按 2.05 MJ 归一，看不出问题。

## 原因

- 打印的是**数字化脉冲的原始积分能量**（NIF 发次 N221204，2.05 MJ）；
- 下一步把功率整体缩放到标称能量，但打印语句用的仍是归一前的 `energy` 变量。
- 根因分类：源码行为（日志打印点在归一之前/用了旧变量）。

**源码机制**：
```
beams_hybrid.r:L34-L36   energy = sum(...)/2;                 $-- 归一前积分
                          power  = power/energy[#energy]*3e+13; $-- 归一到 3 MJ
beams_hybrid.r:L117      p(encode("      energy = %g MJ",energy / 1.0e13));
```

## 修复

- 做物理分析时以**归一那一行**为准（每个算例 `grep -n 'power = power/energy' cases/M3D_*/beams_*.r`）；
- 更可靠的办法：对 `output.csv` 的 `laserin × dt` 积分，得到注入**对称块**的能量
  （应为 标称能量 / 48）。实测 `M3D_spherical_1G_25k`：62.50 kJ = 3.000 MJ / 48。

## 锚点

- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/beams_hybrid.r:L34-L36` — 脉冲积分与归一
- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/beams_hybrid.r:L115-L119` — 打印归一前的 energy
- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/beams_NIF.r:L34-L36` — NIF 算例归一到 2.05e13 erg
- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/ascii_output.r:L51-L52` — output.csv 的 laserin/laserabs 列

## 预防

- 读任何“程序打印出来的输入量”时，先确认它是在参数最终确定之前还是之后打印的。
- 核对输入能量的标准动作：积分 `laserin`。

## 延伸

- 对应 skill：`.claude/skills/multi-3d-physics/knowledge/pitfalls.md`、`multi-3d-case-runner/knowledge/overview.md`
- 中文手册：MULTI-3D_manual_zh.pdf §7.2

---

## 维护日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建 | claude |
