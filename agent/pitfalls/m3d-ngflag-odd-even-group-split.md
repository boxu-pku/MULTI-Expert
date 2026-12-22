---
title: "3D 多群的 ngflag=1 让奇偶群交替求解：单步结果带奇偶差异，诊断量会逐步抖动"
category: 算例运行
severity: 警告（能跑，但逐步诊断量不宜直接使用）
first_seen: 2026-12-21
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 多群
  - ngflag
  - 辐射输运
  - 群结构
  - 诊断量
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L131-L146
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L86-L87
---

# 3D 多群的 ngflag=1 让奇偶群交替求解

## 错误信息 / 现象

- 20 群算例的 `output.csv` 里 `radpow`、`enghost`、`ssi_pnodes` 等逐步有小幅奇偶抖动；
- 只看某一个时间步的三维场（`B<时间>` 里的 `Tr`）会带有“这一步只解了一半群”的痕迹；
- 把 `ngflag` 从 1 改成 0 后机时约翻倍。

## 原因

`ng == 20` 且 `ngflag` 非零时，20 个群被拆成奇、偶两组，每步只解其中一组（10 群），源函数加倍；
相邻两步合起来才覆盖全部 20 群。这是 Ramis 为省机时做的折中，依赖时间步足够小、物理量逐步变化小。

**源码机制**：
```
radia.r:L131-L133   if(ng == 20 & ngflag){  if(state.step%2){  volambdas = volambdas[2:4:...:20]; ...
radia.r:L142-L145   for(...) { fs#i = 2 * fs#i;  dfdts#i = 2 * dfdts#i; }
```
- 根因分类：源码行为（有意设计）。

## 修复

- 需要逐步平滑的诊断量或“干净”的单步场：把 `ngflag` 设为 0（每步解全部群，机时约 ×2）；
- 或者对诊断量做两步平均/只看段末值；
- 灰体算例（`ng = 1`、`ngflag = 0`）不受影响。

## 锚点

- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L131-L146` — 奇偶群拆分与源函数加倍
- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L86-L87` — ng、ngflag 出厂值
- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L204-L237` — 方向循环（每步一个随机方向）

## 预防

- 比较灰体与多群结果、或做收敛性研究时，固定 `ngflag = 0`。
- 报告里写明 `ng`、`ngflag` 的取值。

## 延伸

- 对应 skill：`.claude/skills/multi-3d-physics/knowledge/radia.md`
- 中文手册：MULTI-3D_manual_zh.pdf §7.4

---

## 维护日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建 | claude |
