---
title: "两套 matplotlib 并存时，导入 Axes3D 报 No module named 'matplotlib.tri.triangulation'"
category: 本机特定
severity: fatal（程序报错终止）
first_seen: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - matplotlib
  - mpl_toolkits
  - Axes3D
  - python3 -s
  - site-packages
  - 出图
source_anchors:
  - .claude/skills/multi-3d-postproc/tools/make_figs.py:L22-L35
---

# 两套 matplotlib 并存时，导入 Axes3D 失败

## 错误信息 / 现象

### 形式 1：`from mpl_toolkits.mplot3d import Axes3D` 抛 ModuleNotFoundError
```
~/.local/lib/python3.12/site-packages/matplotlib/projections/__init__.py:63: UserWarning: Unable to import Axes3D.
  This may be due to multiple versions of Matplotlib being installed ...
  File "/usr/lib/python3/dist-packages/mpl_toolkits/mplot3d/axes3d.py", line 35, in <module>
    from matplotlib.tri.triangulation import Triangulation
ModuleNotFoundError: No module named 'matplotlib.tri.triangulation'
```
2026-12-22 用 `multi-3d-postproc/tools/make_figs.py` 出 MG_130k 的诊断图时踩到。

### 形式 2：同一台机器上别的出图脚本"没事"
不导入 3D 投影的脚本（如 `plot_3d_history.py`）不受影响，所以这个坑只在用到 `projection='3d'` 的脚本上冒头。

## 原因

本机同时装了两套 matplotlib，默认 `python3` 取到的 `matplotlib` 与 `mpl_toolkits` 不是同一套（2026-12-22 实测）：

| 包 | 版本 | 来源 |
|---|---|---|
| `matplotlib` | 3.11.1 | `~/.local/lib/python3.12/site-packages/`（用户 site-packages，排在 `sys.path` 前面） |
| `mpl_toolkits` | 3.6.3 | `/usr/lib/python3/dist-packages/`（系统 apt） |

用户 site-packages 下没有顶层 `mpl_toolkits`，于是它落到系统版；系统 3.6.3 的 `axes3d.py` 第 35 行去
`matplotlib.tri.triangulation` 导入 `Triangulation`，而 3.11.1 里没有这个模块名。

- 根因分类：**本机特定**（环境）。
- 加 `python3 -s` 后两者都取系统 3.6.3，`Axes3D` 导入成功（实测）。

## 修复

1. 临时：用 `python3 -s <脚本>` 运行（`-s` = 不把用户 site-packages 加进 `sys.path`）。
2. 长期（脚本自保）：在导入 matplotlib 之前比较 `matplotlib` 与 `mpl_toolkits` 所在的
   site-packages/dist-packages 根目录，不同就以 `-s` 重新执行自己。`make_figs.py` 已内置：
   `.claude/skills/multi-3d-postproc/tools/make_figs.py:L22-L35`（`_escape_mixed_matplotlib`）。

```bash
python3 -c "import matplotlib, mpl_toolkits; print(matplotlib.__version__, matplotlib.__file__); print(mpl_toolkits.__file__)"
python3 -s $MULTI_ROOT/.claude/skills/multi-3d-postproc/tools/make_figs.py <算例目录> <输出目录>
```

## 锚点

- `.claude/skills/multi-3d-postproc/tools/make_figs.py:L22-L35` — 检测两套 matplotlib 并以 `-s` 自重启

## 预防

- 用到 3D 投影的脚本：要么固定用 `python3 -s`，要么内置同样的自检。
- 看到 "Unable to import Axes3D … multiple versions of Matplotlib" 这条 warning 就是这个坑的前兆，别当噪音忽略。

## 延伸

- 相关踩坑：`matplotlib-data-driven-labels-audit.md`（标注审计，同一类出图脚本）
- 对应 skill：`.claude/skills/multi-3d-postproc/knowledge/pitfalls.md` §3 第 6 条、`python_recipes.md` §6

---

## 维护日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（MG_130k 后处理时踩到，`-s` 实测通过） | claude |
