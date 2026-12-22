---
title: "3D 续算的语义：删 RESTART 会从头重算、跑完后再 RUN 会重算最后一段、续算时改参数会生效"
category: 算例运行
severity: 警告（不报错，但结果可能与预期不符）
first_seen: 2026-12-21
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - RESTART
  - 续算
  - 状态链
  - 引擎
  - 参数
source_anchors:
  - MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L113-L141
  - MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L143-L168
---

# 3D 续算的语义

## 错误信息 / 现象

没有任何报错，但有四种容易踩的情形：

### 形式 1：删了 RESTART* 再运行，模拟从 t = 0 重来
`output`、`output.csv` 是追加写，旧的行还在；`B<时间>` 等文件被新运行覆盖——新旧数据混在一个目录里。

### 形式 2：正常跑完后再执行一次 ./RUN
不会“无事发生”，而是从倒数第二段的末状态重算最后一段（最后一段的结果在报告“结束”时没有压入状态链）。

### 形式 3：续算时改了 parameters.r
改动**会**生效（源文件重新编译，每步都读 `specs.param`），但 `newstate()` 不会再被调用——网格、初始密度、材料列表保持旧状态里的样子。

### 形式 4：被终止的运行
状态链里保留着最近几个段的末状态，续算最多损失不足一段的步子；日志续写、`output.csv` 没有新表头。

## 原因

- 引擎启动时 `get_state`：目录里有 `RESTART*` 就读最后一个健康的继续；一个都没有才调用 `newstate`；
- 段积分返回“结束”码时主循环直接退出，不执行 push；
- `specs.param` 是运行期每步读取的，状态文件只保存 state。
- 根因分类：源码行为（设计如此）。

**源码机制**：
```
MULTI2025.r:L145-L150   if (#lst == 0) { state = exec(specs.ctrl.newstate,[specs]); push_state(...); return(state); }
MULTI2025.r:L119-L123   if (res.code == 0) { break; }      $-- 结束：不 push
```

## 修复

- 想从头算：先按 multi-3d-case-runner 的“从头开始”流程清掉 `RESTART*`、`output*`、`B*` 等，再 `./RUN`。
- 想续算：什么都别删（尤其 `RESTART*`、`solid3dA/B`、`static_cn*`），直接 `./RUN`。
- 跑完的算例不需要再运行；要重算请清理。

## 锚点

- `MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L113-L141` — 主循环（结束码不 push）
- `MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L143-L168` — get_state
- `MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L180-L198` — push_state 与链长修剪
- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/User.r:L47` — nrestart（保留的状态文件数）

## 预防

- 动 `RESTART*` 之前先想清楚要“续”还是“重来”。
- 续算时在算例目录留一行备注（何时、为何中断、改了什么）。

## 延伸

- 相关踩坑：`m3d-case-clear-no-script.md`、`m3d-output-csv-duplicated-steps.md`
- 对应 skill：`.claude/skills/multi-3d-architecture/knowledge/dt_engine.md`、`multi-3d-case-runner/recipes/resume_interrupted.md`
- 中文手册：MULTI-3D_manual_zh.pdf §9.2、§11.3

---

## 维护日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建 | claude |
