---
title: "skill 文档里的 validation_cases/<材料>Check 路径已过时：2026-08-13 起归组为 validation_cases/<材料>/<材料>Check"
category: 文档过时
severity: 警告（照着旧路径找不到算例；锚点机检会报“找不到文件”）
first_seen: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - validation_cases
  - 路径
  - 目录约定
  - 文档过时
  - 锚点
  - TiCheck
source_anchors:
  - validation_cases/README.md:L3-L11
---

# skill 文档里的 validation_cases/<材料>Check 路径已过时

## 错误信息 / 现象

- 2026-08-11 写入 skill 的一批引用（multi-case-runner、multi-1d-ife、multi-material-migration、
  multi-visualize）用的是平铺路径 `validation_cases/TiCheck/`，现在目录里找不到；
- 锚点机检（`agent/check_anchors.py`）报：
```
✗ .claude/skills/multi-case-runner/knowledge/overview.md:8  无法解析: validation_cases/TiCheck/RUN:L2-L16  (找不到文件)
✗ .claude/skills/multi-1d-ife/knowledge/input_cards.md:10  文件不存在: validation_cases/TiCheck/data.in:L12-L86
```

## 原因

- `validation_cases/` 自 2026-08-13 起改为**按材料归组**：
  `<材料>/<材料>Check/`（迁移验收算例）、`<材料>/hugoniot_T<强度>/`、`<材料>/hugoniot_summary/`；
- 目录重组了，skill 文档没有跟着改。skill 建成时的“148 个锚点全量机检通过”没有留下可重跑的脚本，
  之后目录一变就无从发现。
- 根因分类：文档过时。

## 修复

- 平铺路径 → 归组路径：`validation_cases/TiCheck` → `validation_cases/Ti/TiCheck`；
- 描述约定的地方（“建 1D 验收算例（validation_cases/<X>Check）”）改为
  `validation_cases/<X>/<X>Check`；
- 2026-12-22 已在 MULTI-Expert v1.1 升级中统一修正，并把机检脚本固化到 `agent/check_anchors.py`。

## 锚点

- `validation_cases/README.md:L3-L11` — 目录约定（按材料归组）

## 预防

- 目录约定变更时同步改 skill 文档与《材料迁移验证规范》；
- 每次改动 skill 或 `validation_cases/` 之后跑一遍
  `python3 agent/check_anchors.py`（现在全量通过的标准是“问题 0 处”）。

## 延伸

- 对应 skill：`.claude/skills/multi-case-runner/recipes/ticheck.md`、`multi-1d-ife/knowledge/input_cards.md`、
  `multi-material-migration/knowledge/case_design.md`
- 治理文档：材料迁移验证规范.md §3、§E

---

## 维护日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（MULTI-Expert v1.1 升级时机检发现） | claude |
