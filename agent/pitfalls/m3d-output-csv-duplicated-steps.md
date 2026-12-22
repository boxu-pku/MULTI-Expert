---
title: "3D 的 output.csv 因重试出现重复步号、续算后没有表头：直接画曲线会错"
category: 算例运行
severity: 警告（能跑，但后处理结果错）
first_seen: 2026-12-21
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - output.csv
  - 重试
  - 步号
  - 表头
  - 后处理
  - 续算
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/ascii_output.r:L42-L56
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/ascii_output.r:L89-L92
---

# 3D 的 output.csv 因重试出现重复步号、续算后没有表头

## 错误信息 / 现象

### 形式 1：同一步号出现多次，时间倒退
引擎重试失败的段时，从段首重算，同一步号再次写入。例如 `M3D_spherical_1G_25k` 的
`output.csv` 共 680 行数据，去重后只有 470 步。直接按行号画 dt 或能量曲线会出现锯齿/回折。

### 形式 2：续算后的文件没有表头
`output.csv` 的表头只在 `state1.time == 0` 时写一次；中断后 `./RUN` 续算是追加，没有新表头。
用按表头取列名的工具读会失败或读错列。

### 形式 3：失败步在 output 里有块、在 csv 里没有行
`ascii_output()` 对失败步只打印 `CRASH BY` 与 `rem =`，不写 csv 行——csv 的行数少于
`compute()` 块数是正常的。

## 原因

- 引擎以“段”为单位重试（见 MULTI2025），被重算的步会再次调用 `ascii_output`；
- 表头写入条件是首步。
- 根因分类：源码行为（设计如此，非 bug）。

**源码机制**：
```
ascii_output.r:L42-L56   list <- ["step", state2.step]; ...      $-- 每步一行
ascii_output.r:L89-L91   if(state1.time==0){ filewrite("output.csv", -2, head:"\n"); }
```

## 修复

后处理前先整理。注意每行以分号结尾（15 个字段，最后一个是空的），列名只给 14 个会让 pandas
把第一列当成索引而错位——要补一个占位列名并加 `index_col=False`。以下片段在
`M3D_spherical_1G_25k` 上实测（2026-12-22）：680 行 → 470 步，`laserin×dt` 积分 = 62.50 kJ：

```python
import pandas as pd
cols = ["step","time","dt","mode","enint","enkin","enghost","nrays","laserin","laserabs",
        "radpow","ssi_pnodes","ssi_penerg","hash"]
df = pd.read_csv("output.csv", sep=";", header=None, names=cols + ["_"], index_col=False, dtype=str)
df = df[pd.to_numeric(df["step"], errors="coerce").notna()].astype(float)   # 丢掉表头行
df = df.groupby("step", as_index=False).last()      # 每个步号取最后一条 = 被接受的那次
```

GUI 的 `scanoutput` 有对应开关（源码里的 `valid_steps`）；pgfplots 直接读 csv 前也要先生成去重后的文件。

**pandas 的第二个坑**：列名 `dt` 与 Series 的 `.dt` 访问器同名，`for _, r in df.iterrows(): r.dt` 报
`AttributeError: Can only use .dt accessor with datetimelike values`（字符串/数值 dtype 都一样，2026-12-22
实测）——逐行取值写 `r['dt']`。去重 + ×对称块数换算 + PRL 风格出图已封装为 multi-3d-postproc 的
`tools/plot_3d_history.py`（`python_recipes.md` §3.9）。

## 锚点

- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/ascii_output.r:L42-L56` — csv 各列
- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/ascii_output.r:L89-L92` — 表头只在首步写
- `MULTI-3D.2026.2/r94/26_M3DPPS/scanoutput.r:L273` — scanoutput 的有效步筛选
- `MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L217-L270` — 段积分与重试

## 预防

- 任何基于 `output.csv` 的曲线/积分都先按步号去重取最后一条。
- 续算后的 csv 手动补表头，或读取时显式给列名。

## 延伸

- 对应 skill：`.claude/skills/multi-3d-postproc/knowledge/pitfalls.md`、`multi-3d-case-runner/knowledge/monitoring_restart.md`
- 中文手册：MULTI-3D_manual_zh.pdf §9.7、§12.1

---

## 维护日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建 | claude |
| 2026-12-22 | 补 pandas `dt` 列名撞 `.dt` 访问器的坑与封装工具指针 | claude |
