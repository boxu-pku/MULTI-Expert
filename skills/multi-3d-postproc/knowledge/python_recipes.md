---
title: 不靠 GUI 的 Python 分析路线（r94io.py 配方）
skill: multi-3d-postproc
category: recipes
source_anchors:
  - .claude/skills/multi-3d-postproc/tools/r94io.py:L28-L50
  - .claude/skills/multi-3d-postproc/tools/make_figs.py:L79-L91
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/binary_output.r:L113-L145
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/ascii_output.r:L89-L91
  - .claude/skills/multi-3d-postproc/tools/plot_3d_history.py:L53-L61
  - .claude/skills/multi-3d-postproc/tools/plot_3d_history.py:L140-L168
  - .claude/skills/multi-3d-postproc/tools/make_figs.py:L22-L35
  - .claude/skills/multi-3d-postproc/tools/make_figs.py:L113-L116
  - MULTI-3D_manual_zh.pdf §12.4
doc_ref: "MULTI-3D_manual_zh.pdf §12.4（不靠 GUI：用 Python 读取三维场）、§5.9（能量收支）"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - Python
  - r94io
  - matplotlib
  - output.csv
  - 能量收支
  - 八面体对称
  - PRL 风格
---

# 不靠 GUI 的 Python 分析路线

> **TL;DR**：用 tools/r94io.py 三行读出任意 B\<时间\>/RESTART/solid3d*；画径向分布、按 48 个
> 八面体对称操作镜像成整靶、剔 output.csv 重试重复步、算能量收支——全部配方有 1G_25k 实测兜底。

## 1. 原理 / 设计动机

所有结果文件都是自描述的 r94A 格式（见 `data_formats.md`），30 行 Python 即可解析，无需编译 MULTI 工具与 X11。

## 2. 源码实际实现 / 权威定义

### 2.1 r94io.py 的 API

| 函数 | 锚点 | 输入/输出 |
|---|---|---|
| `load(path)` | `.claude/skills/multi-3d-postproc/tools/r94io.py:L28-L34` | 路径 → 结构返回 dict、列表返回 list、向量返回 numpy 数组；非 r94A 抛 ValueError |
| `as_dict(obj)` | `.claude/skills/multi-3d-postproc/tools/r94io.py:L36-L41` | r94 结构 → dict（剥成员名尖括号）；非结构原样返回 |
| `load_case_dump(casedir, time)` | `.claude/skills/multi-3d-postproc/tools/r94io.py:L43-L50` | 读 `B<time>` 并把 cn 指向的 static_cn 展开成数组，返回 `(data, cn)` |

注意：`load_case_dump` 内部用 `f'B{time:g}'` 格式化——**time 必须传数值**（如 `2e-9`），传字符
串 `'2e-09'` 会抛 `ValueError: Unknown format code 'g'`（2026-12-22 实测踩到）；或绕开它用
`load+as_dict` 后自己 `load(casedir+'/'+d['cn'])`。B 成员节点/单元属性的权威定义在
`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L113-L145`（r/T/Tr 节点量，
depo/rho/zeff/int/f1..f8 单元量，cn 是文件名字符串；详见 `data_formats.md` §3）。

## 3. 要点速查：常用配方
### 3.1 读 B 文件画径向分布

```python
import sys; sys.path.insert(0, '$MULTI_ROOT/.claude/skills/multi-3d-postproc/tools')
import numpy as np, r94io
case = '$MULTI3D_ROOT/cases/M3D_spherical_1G_25k'
d, cn = r94io.load_case_dump(case, 6e-9)          # time 传数值！
r = np.asarray(d['r'], float).reshape(-1, 3)      # 节点坐标 (N,3) cm
rad = np.sqrt((r**2).sum(1))
# plt.loglog(rad, np.maximum(d['T'], 1e-3), '.', ms=1)   # 节点量 T；单元中心 r[cn.reshape(-1,4)-1].mean(1)
```

径向三联图/三维散点/网格截面的完整版本见 `.claude/skills/multi-3d-postproc/tools/make_figs.py`。
### 3.2 八面体群镜像成整靶

1/48 对称块 → 整球：对坐标施加全部 48 个"带符号置换"（3! 置换 × 2³ 符号，
`.claude/skills/multi-3d-postproc/tools/make_figs.py:L80-L83` 构造镜像表 imgs），场值平铺；
前提是算例为八面体对称块（RESTART 的 `gclass=<octa>`，1G_25k 实测如此）。

```python
# .claude/skills/multi-3d-postproc/tools/make_figs.py:L84-L89
def reflect(p):
    out = []
    for perm, sg in imgs:
        q = p[:, list(perm)] * np.array(sg)
        out.append(q)
    return np.vstack(out)
```
### 3.3 统计 solid3dA 各区域单元数（cell.id）

```python
sA = r94io.as_dict(r94io.load(case + '/solid3dA'))
cid = np.asarray(r94io.as_dict(sA['cell'])['id']).reshape(-1)   # 区域号(1起)
u, cnt = np.unique(cid, return_counts=True)
```

1G_25k 实测（2026-12-22）：solid3dA 共 24178 单元，id1–5 依次 **812 / 3264 / 10560 / 3422 / 6120**；
solid3dB 共 25747 单元，依次 **812 / 3264 / 8448 / 8264 / 4959**。t=0 各区域主导材料（由 B0 的
f1..f5 实测）：id1 腔内低密度 DT 气（ρ≈4e-4）、id2 DT 冰（ρ≈0.25）、id3 HDC 壳（ρ≈3.52，掺少
量 W）、id4 He 填充、id5 U 腔壁（ρ=19.05）；区域↔材料对应随算例变化，勿硬编码。其它 solid3d 标
量：ncore=8、extmin=0.15 cm、sangle=0.26179939（π/12，即 1/48×4π）。
### 3.4 读 RESTART

`r94io.as_dict(r94io.load(case+'/RESTART46'))` 得 dict（成员见 `data_formats.md` §4）。RESTART
是**段末**状态，time 可能落后于 csv 末行（实测 RESTART46 time=9.94e-09 vs 末行 1.0157e-08）。
### 3.5 output.csv：重试导致步号重复

失败步也写一行（res.code==2 分支），表头只在 time==0 写一次（
`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/ascii_output.r:L89-L91`）。1G_25k 实测：680 行数据、
470 个唯一步号、160 个步号重复、最多重复 8 次。**画曲线前按步号取最后一条**：

```python
import csv
rows = list(csv.DictReader(open(case + '/output.csv'), delimiter=';'))
last = {}
for r in rows:
    if r.get('step'): last[int(r['step'])] = r      # 同步号取最后
uniq = [last[s] for s in sorted(last)]
```

pandas 版（`tools/plot_3d_history.py` 的 `load_history`，`.claude/skills/multi-3d-postproc/tools/plot_3d_history.py:L53-L61`）：

```python
import pandas as pd
df = pd.read_csv(case + '/output.csv', sep=';', header=None, names=cols + ['_'], index_col=False, dtype=str)
df = df[pd.to_numeric(df['step'], errors='coerce').notna()].astype(float)   # 丢掉表头行
df = df.groupby('step', as_index=False).last()                               # 同步号取最后一条
```

⚠️ 列名 `dt` 与 pandas 的 `.dt` 访问器同名：`for _, r in df.iterrows(): r.dt` 报
`AttributeError: Can only use .dt accessor with datetimelike values`（2026-12-22 实测，字符串/数值 dtype 都一样），
逐行取值必须写 `r['dt']`。
### 3.6 能量收支（1G_25k，1/48 对称块内的值，2026-12-22 实测计算）

- 激光注入 Σ(laserin×dt) = 6.25e11（erg）= 62.5 kJ；laserabs 与之相等（全程吸收）；×48 = 3 MJ
  （与手册 §5.9 一致）。数值单位为程序内部 cgs（erg），erg 换算未经源码验证。
- 末态（step 470，t=1.0157e-08 s）：enint = 30.6 kJ、enkin = 9.3 kJ、enghost = −363 J（可忽略）；
  约 49% 激光能量留为内能、15% 转为动能（手册 §5.9 口径）。均为**对称块内**值，整靶乘 48。
### 3.7 用 pgfplots 直接读 output.csv（手册 §12.4 注）

```latex
\begin{axis}[col sep=semicolon, xlabel={time (ns)}]
\addplot table[x expr=\thisrow{time}*1e9, y expr=\thisrow{enint}/1e10] {output.csv};
\end{axis}
```
（正式图请先按 §3.5 去重，或用 scanoutput 的 valid 口径生成过滤后的 csv。）
### 3.8 matplotlib 中文与数学字体

本机需显式注册 Noto CJK，否则中文豆腐块；mathtext 保持 dejavusans（CJK 字体无数学字形）：

```python
from matplotlib import font_manager as fm
fm.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family': ['Noto Sans CJK JP', 'DejaVu Sans'],
                     'axes.unicode_minus': False, 'mathtext.fontset': 'dejavusans'})
```
（`.claude/skills/multi-3d-postproc/tools/make_figs.py:L41-L49` 同款。）发布级曲线图（PRL 风格）**不属
于本 skill**：用 multi-prl-figure skill 的配方出图，本 skill 只负责读数；唯一的例外是 3D 的能量/激光功率
历史曲线——已按该配方封装为 `tools/plot_3d_history.py`（§3.9）。

### 3.9 一条龙：能量/激光功率历史曲线出版图（plot_3d_history.py）

```bash
python3 $MULTI_ROOT/.claude/skills/multi-3d-postproc/tools/plot_3d_history.py \
    <算例目录> <输出目录> [--nsym 48] [--t-end 10.4] [--tag 标签] [--label 图内名]
```

- 输入 `output.csv`，内部做 §3.5 的去重；输出 `<标签>_history_pub.png`（4.8×5.9 in 双面板：上 = 内能/动能 MJ，
  下 = 激光入射/吸收功率 TW，共享时间轴）和 `<标签>_history_summary.txt`（激光能量、吸收率、末态内能/动能、
  鬼能量极值、步数、dt 范围 + 重叠检测报告）。输出目录放算例目录**之外**。
- 单位：csv 的能量/功率是**对称块内**值，脚本乘 `--nsym`（八面体块 48、NIF 扇区 16）换算成整靶等效值（
  `.claude/skills/multi-3d-postproc/tools/plot_3d_history.py:L192-L196`）；注入能量 = Σ(laserin×dt)。
- 风格按 multi-prl-figure 的配方；图例与总能角标自动选位（
  `.claude/skills/multi-3d-postproc/tools/plot_3d_history.py:L140-L168`），程序化重叠检测覆盖图例/角标两两、
  对刻度标签与轴标、对曲线采样点。
- **退出码**：0 = CLEAN；2 = COLLISION（所有候选位置都压线，已退到命中最少的一档并在 summary 里报明细）——
  要人工看图处理，不能当发布件。数据只到脉冲前期时纵轴量程小、早期低功率脚显得高，角标/图例会自动换位置
  （2026-12-22 在 MG_130k 进行中数据上实测：下图例改横排、角标换到右下）。
- 实测（2026-12-22）：1G_25k（470 步）CLEAN——激光 3.000 MJ、末态内能 1.470 MJ、动能 0.446 MJ、峰值 652.3 TW。

## 4. 典型用法

一键出三张示例图（matplotlib Agg 后台）：`python3 $MULTI_ROOT/.claude/skills/multi-3d-postproc/tools/make_figs.py <算例目录> <输出目录>`。
脚本自建输出目录；本机若有两套不配套的 matplotlib，它在导入前自检并以 `-s` 重启自己，不用手动加参数（
`.claude/skills/multi-3d-postproc/tools/make_figs.py:L22-L35`）。网格截面图标题里的单元数从数据现算（
`.claude/skills/multi-3d-postproc/tools/make_figs.py:L113-L116`），标注锚点按球形腔几何放、文字带白底。

一键出历史曲线出版图（见 §3.9）：`python3 $MULTI_ROOT/.claude/skills/multi-3d-postproc/tools/plot_3d_history.py <算例目录> <输出目录> --nsym 48`。

## 5. 与其他部分的耦合

| 方向 | 关联部分 | 关系 |
|---|---|---|
| 依赖 | data_formats.md | r94A 字节布局是本配方的解析依据 |
| 下游 | multi-prl-figure skill（GUI 探索走 gui_workflow.md） | 拿本 skill 读出的数组出发布级图 |

## 6. 常见错误

| 错误信息 | 原因 | 修复 |
|---|---|---|
| `Unknown format code 'g'` | load_case_dump 传了字符串时刻 | 传数值 6e-9，或改用 load+as_dict |
| 中文方块/曲线锯齿/cn 越界 | 未注册 CJK / 未剔重试步 / cn 忘了从 1 起 | §3.8 addfont / §3.5 取最后 / 先减 1 |
| `Can only use .dt accessor with datetimelike values` | output.csv 的列名 `dt` 撞上 pandas 的 `.dt` 访问器（写了 `r.dt`） | 写 `r['dt']`（§3.5） |
| 导入 `Axes3D` 时 `No module named 'matplotlib.tri.triangulation'` | 本机两套 matplotlib 不配套：`~/.local` 的 3.11.1 + 系统 `mpl_toolkits` 3.6.3 | `make_figs.py` 已自动以 `-s` 重启；别的脚本用 `python3 -s`（`agent/pitfalls/python-dual-matplotlib-mplot3d-conflict.md`） |
| `FileNotFoundError: …/py_profiles.png` | 输出目录不存在（2026-12-22 之前的版本不建目录） | 现脚本自建；旧版先 `mkdir -p` |
| `plot_3d_history.py` 退出码 2 | 图例/角标所有候选位置都压曲线（summary 末尾有 COLLISION 明细） | 人工看图：调 `--t-end`、换 `--label` 长度，或按 multi-prl-figure 手工排版 |

## 7. 已知陷阱 / 与文档的差异

- 能量单位：csv 与 B 文件数值均为程序内部单位（erg 量级），换算未经源码逐行验证，跨程序对比前先
  自洽校核（激光注入 vs enint+enkin）；重复步见 agent/pitfalls/m3d-output-csv-duplicated-steps.md。
- `plot_3d_history.py` 的整靶换算只是"对称块内值 × nsym"，对八面体对称块成立；非对称算例（整靶建模）
  要传 `--nsym 1`。角标里的 E 是逐步**矩形和** Σ(laserin×dt)，不是脉冲的解析积分：1G_25k 实测 ×48 = 3.000 MJ，
  与归一化后的脉冲能量 3.0 MJ 一致到 3 位；换算别的脉冲时拿归一化能量核对一下再用。
- `solid3dA/B`、`static_cn*`、`B<时间>`、`output*` 都是**运行之后**才生成的产物；从未运行过的算例目录里只有源文件
  （`M3D_spherical_MG_25k` 就没有 `solid3dA`）。引用"实测数据"要写真正读过的那个算例——中文手册曾把 1G_25k 的
  区域表和网格图记在 MG_25k 名下，2026-12-22 已更正（两者除 `parameters.r` 的 `ng`/`ngflag` 外文件相同，网格相同）。

## 8. 延伸阅读

- 相关条目：`overview.md`、`data_formats.md`、`gui_workflow.md`
- 手册：MULTI-3D_manual_zh.pdf §12.4（Python 读取示例与径向分布图）、§5.9（能量收支）

## 9. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（全部数字为 1G_25k 产物 2026-12-22 实测） | claude |
| 2026-12-22 | 新增 §3.9（plot_3d_history.py 一条龙）、§3.5 pandas 去重版与 `dt` 列名坑、§6 两行 | claude |
| 2026-12-22 | make_figs.py 修复后同步锚点（+32/+33 行）；§4 补自检重启与单元数现算；§6 补两行；§7 补"运行产物"一条 | claude |
