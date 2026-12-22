#!/usr/bin/env python3
"""plot_3d_history.py — MULTI-3D 算例历史曲线出版图（IM_tool PRL 风格，multi-prl-figure 配方）

用法：
    python3 plot_3d_history.py <算例目录> <输出目录> [--nsym 48] [--t-end 10.4] [--tag 标签]

输入：<算例目录>/output.csv（重试造成的重复步号自动剔除：每个步号取最后一条）。
输出（<输出目录>/ 下）：
    <标签>_history_pub.png   双面板：上 = 内能/动能（MJ），下 = 激光入射/吸收功率（TW），共享时间轴
    <标签>_history_summary.txt  关键数字（能量收支、吸收率、鬼能量、步数）

单位说明：output.csv 的功率与能量都是**对称块内**的值；本脚本乘以 --nsym（八面体对称块
= 48，NIF 1/16 扇区 = 16）换算成整靶等效值，图上按整靶标注。

风格要点（用户 2026-09 多轮指正的收敛结果，见 skill multi-prl-figure）：
4.8×5.9 in 双面板 sharex、轴标 13 / 刻度 12 / 图例 10.5、仅左下刻度、无标题（算例名右上角
粗体）、纯英文、线性坐标、时间轴从 0 起、激光面板角标只标总能、图例放空白区；
出图前做程序化重叠检测（图例/标注两两、对刻度标签与轴标、对曲线采样点）；有碰撞时自动换
图例位置（竖排→横排→小字号）和总能角标位置重试，仍不行则退出码 2 并在 summary 里报 COLLISION。

注意：列名 `dt` 与 pandas 的 `.dt` 访问器同名，取行内值必须写 row['dt']。
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

IM_TOOL = os.environ.get("IM_TOOL", "/home/ubuntu/local/IM_tool/IM_tool")
sys.path.insert(0, IM_TOOL)
import warnings  # noqa: E402  —— 必须早于 pyplot 导入：Axes3D 警告在 import 时触发
warnings.filterwarnings("ignore", message="Unable to import Axes3D")            # 未用到 3D 投影
warnings.filterwarnings("ignore", message=".*not compatible with tight_layout.*")  # sharex 双面板
from im_app.core.plot_style import PRL_COLORS, PRL_STYLE, apply_prl_style  # noqa: E402

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib as mpl  # noqa: E402
mpl.rcParams.update(PRL_STYLE)
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.transforms import Bbox  # noqa: E402

CSV_COLS = ["step", "time", "dt", "mode", "enint", "enkin", "enghost", "nrays",
            "laserin", "laserabs", "radpow", "ssi_pnodes", "ssi_penerg", "hash"]
_LOCS = ["upper left", "upper right", "lower right", "lower left", "center left",
         "center right"]
LEGEND_CANDIDATES = ([(loc, 1, None) for loc in _LOCS] +          # 竖排，六个角
                     [(loc, 2, None) for loc in _LOCS[:4] + ["upper center", "lower center"]]
                     + [(loc, 2, 9.0) for loc in _LOCS[:4] + ["upper center", "lower center"]])


def load_history(case_dir):
    """读 output.csv → 去重后的 DataFrame（float）。表头行自动丢弃。"""
    fp = os.path.join(case_dir, "output.csv")
    df = pd.read_csv(fp, sep=";", header=None, names=CSV_COLS + ["_"],
                    index_col=False, dtype=str)
    n_raw = len(df)
    df = df[pd.to_numeric(df["step"], errors="coerce").notna()].astype(float)
    df = df.groupby("step", as_index=False).last()          # 每个步号取被接受的那次
    return df, n_raw


def _text_boxes(ax, fig):
    """本面板里需要互检的文字盒。返回 (可动盒, 静态盒)：
    可动 = 图例 + 所有 ax.texts（算例名、角标），要查对曲线的命中；
    静态 = 刻度标签 + 轴标，只参与两两互检（图例挪到坐标区外时会压到它们）。"""
    ren = fig.canvas.get_renderer()
    boxes, static = {}, {}
    leg = ax.get_legend()
    if leg is not None:
        boxes["legend"] = leg.get_window_extent(ren)
    for i, t in enumerate(ax.texts):
        if t.get_text():
            boxes["text%d:%s" % (i, t.get_text()[:18])] = t.get_window_extent(ren)
    for t in ax.get_xticklabels() + ax.get_yticklabels():
        if t.get_text():
            static["tick:%s" % t.get_text()] = t.get_window_extent(ren)
    for name, lab in (("xlabel", ax.xaxis.label), ("ylabel", ax.yaxis.label)):
        if lab.get_text():
            static[name] = lab.get_window_extent(ren)
    return boxes, static


def _curve_hits(ax, boxes):
    """每个文字盒对本面板全部曲线采样点的命中数（先按 xlim/ylim×1.16 裁剪视界外点）。"""
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    dx, dy = (x1 - x0) * 0.08, (y1 - y0) * 0.08
    hits = {k: 0 for k in boxes}
    for ln in ax.get_lines():
        xy = np.asarray(ln.get_xydata())
        if len(xy) == 0:
            continue
        m = ((xy[:, 0] >= x0 - dx) & (xy[:, 0] <= x1 + dx) &
             (xy[:, 1] >= y0 - dy) & (xy[:, 1] <= y1 + dy))
        if not m.any():
            continue
        pts = ax.transData.transform(xy[m])
        for key, bb in boxes.items():
            inside = ((pts[:, 0] >= bb.x0) & (pts[:, 0] <= bb.x1) &
                      (pts[:, 1] >= bb.y0) & (pts[:, 1] <= bb.y1))
            hits[key] += int(inside.sum())
    return hits


def _pair_hits(boxes, static):
    """可动盒两两 + 可动盒对静态盒的相交对。"""
    out = []
    items = list(boxes.items())
    for a in range(len(items)):
        for b in range(a + 1, len(items)):
            if _overlap(items[a][1], items[b][1]):
                out.append((items[a][0], items[b][0]))
    for k, b1 in items:
        for k2, b2 in static.items():
            if _overlap(b1, b2):
                out.append((k, k2))
    return out


def _overlap(b1, b2):
    return not (b1.x1 < b2.x0 or b2.x1 < b1.x0 or b1.y1 < b2.y0 or b2.y1 < b1.y0)


def overlap_report(fig, axes):
    fig.canvas.draw()
    curve_hits, pair_hits, ok = {}, [], True
    for i, ax in enumerate(axes):
        boxes, static = _text_boxes(ax, fig)
        hits = _curve_hits(ax, boxes)
        pairs = _pair_hits(boxes, static)
        curve_hits.update({"ax%d:%s" % (i, k): v for k, v in hits.items()})
        pair_hits += [("ax%d" % i, a, b) for a, b in pairs]
        if any(hits.values()) or pairs:
            ok = False
    return ok, curve_hits, pair_hits


def place_legend(fig, axes, ax, title=None, **legend_kw):
    """依次尝试候选 (位置, 列数, 字号)，取第一个通过重叠检测的。
    title：图例标题（用来承载算例名——规范不允许图内标题，算例名走图例文本）。
    全部候选都压线时**不**把图例挪到坐标区外（那里会压刻度标签和轴标），而是回到
    命中最少的那一档，由调用方如实报 COLLISION、退出码 2，留给人工处理。"""
    def _mk(loc, ncol, fs):
        kw = dict(legend_kw)
        if fs is not None:
            kw["fontsize"] = fs
        leg = ax.legend(frameon=False, title=title, loc=loc, ncol=ncol, **kw)
        if title:
            leg.get_title().set_fontsize(11.5)
            leg.get_title().set_fontweight("bold")
        return leg
    best = None
    for loc, ncol, fs in LEGEND_CANDIDATES:
        _mk(loc, ncol, fs)
        ok, hits, pairs = overlap_report(fig, axes)
        desc = "%s%s%s" % (loc, ", %d col" % ncol if ncol > 1 else "",
                           ", %g pt" % fs if fs else "")
        if ok:
            return desc, ok, hits, pairs
        score = sum(hits.values()) + 100 * len(pairs)
        if best is None or score < best[0]:
            best = (score, desc, loc, ncol, fs)
    _mk(best[2], best[3], best[4])
    ok, hits, pairs = overlap_report(fig, axes)
    return best[1] + " (best of bad)", ok, hits, pairs


ANNOT_CANDIDATES = [  # (x, y, ha, va) 角标候选位置，按优先级
    (0.03, 0.16, "left", "bottom"),     # 左下：早期低功率脚之上
    (0.97, 0.90, "right", "top"),       # 右上：脉冲提前结束时
    (0.97, 0.16, "right", "bottom"),    # 右下：脉冲归零后的空白角
    (0.50, 0.50, "center", "center"),
]


def place_annotation(fig, axes, ax, text):
    """给角标选一个不压任何曲线/图例的位置；都不行就放弃图内角标（数字仍在 summary 里）。"""
    for x, y, ha, va in ANNOT_CANDIDATES:
        ann = ax.annotate(text, xy=(x, y), xycoords="axes fraction", ha=ha, va=va,
                          fontsize=11)
        ok, hits, pairs = overlap_report(fig, axes)
        if ok:
            return (x, y), ok, hits, pairs
        ann.remove()
    return None, *overlap_report(fig, axes)


def make_figure(df, nsym, t_end, label):          # noqa: C901（图件布局，分支都是有意的）
    t = df["time"].values * 1e9                                   # ns
    e_int = df["enint"].values * nsym / 1e13                      # MJ（整靶等效）
    e_kin = df["enkin"].values * nsym / 1e13
    p_in = df["laserin"].values * nsym / 1e19                     # TW（整靶等效）
    p_abs = df["laserabs"].values * nsym / 1e19
    e_laser = float((df["laserin"] * df["dt"]).sum()) * nsym / 1e13   # 注入能量（MJ）

    fig, (ax, axl) = plt.subplots(
        2, 1, figsize=(4.8, 5.9), sharex=True,
        gridspec_kw={"height_ratios": [2.1, 1.0], "hspace": 0.06})
    for a in (ax, axl):
        apply_prl_style(fig, a)
        a.tick_params(which="both", top=False, right=False, labelsize=12)
        a.xaxis.label.set_size(13)          # 双面板 4.8x5.9：轴标降档
        a.yaxis.label.set_size(13)

    # --- 上面板：能量
    ax.plot(t, e_int, color="k", lw=1.7, label="Internal energy")
    ax.plot(t, e_kin, color=PRL_COLORS["red"], lw=1.7, ls="--", label="Kinetic energy")
    ax.set_ylabel("Energy (MJ, full target)")
    ax.set_xlim(0, t_end)                                   # 时间轴从 0 起
    ax.set_ylim(0, max(e_int.max(), e_kin.max()) * 1.06)   # 轴限从数据取
    # 算例名不单独放角落标签：内能曲线一路升到右上角会压住它；改由图例标题承载（见 place_legend）
    # --- 下面板：激光
    axl.plot(t, p_in, color="k", lw=1.9, label="Incident")
    axl.plot(t, p_abs, ls="--", color=PRL_COLORS["red"], lw=1.4, label="Absorbed")
    axl.set_ylim(0, max(p_in.max(), p_abs.max()) * 1.06)
    axl.set_xlabel("Time (ns)")
    axl.set_ylabel("Laser power (TW)")
    # 总能角标：脉冲结束后右下角并不空（激光归零后的零线贴着底边），改放左下角、
    # 早期低功率脚（<12% 高度）之上
    e_text = r"$E$ = %.2f MJ" % e_laser

    # --- 图例入空白区（自动选位 + 重叠检测）
    fig.canvas.draw()
    loc1, ok1, h1, p1 = place_legend(fig, (ax, axl), ax, title=label, fontsize=10.5)
    loc2, ok2, h2, p2 = place_legend(fig, (ax, axl), axl, fontsize=10.5)
    pos, ok3, h3, p3 = place_annotation(fig, (ax, axl), axl, e_text)
    ok = ok1 and ok2 and ok3
    report = ["legend: top=%s  bottom=%s" % (loc1, loc2),
              "E annotation  : %s" % ("placed at %s" % (pos,) if pos else "NOT placed (no clean corner)"),
              "overlap-check: %s" % ("CLEAN" if ok else "COLLISION!")]
    if not ok:
        report += ["  curve hits: %s" % h3, "  pairs: %s" % p3]

    # --- 保存（tight + pad 0.3）与数字
    stats = {
        "e_laser_MJ": e_laser, "e_int_MJ": float(e_int[-1]), "e_kin_MJ": float(e_kin[-1]),
        "abs_frac": float((df["laserabs"] * df["dt"]).sum() /
                          max((df["laserin"] * df["dt"]).sum(), 1e-300)),
        "p_peak_TW": float(max(p_in.max(), p_abs.max())),
        "ghost_max_J": float(np.abs(df["enghost"]).max()) / 1e7,
        "t_end_ns": float(t[-1]), "steps": int(df["step"].max()),
        "dt_min_ps": float(df["dt"].min() * 1e12), "dt_max_ps": float(df["dt"].max() * 1e12),
        "ssi_pnodes_max": float(df["ssi_pnodes"].max()),
    }
    return fig, stats, report


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("case_dir")
    ap.add_argument("out_dir")
    ap.add_argument("--nsym", type=int, default=48,
                    help="对称块数（八面体 1/48 块 = 48；NIF 1/16 扇区 = 16）")
    ap.add_argument("--t-end", type=float, default=None,
                    help="时间轴上限 (ns)，默认 = 数据最大时间×1.04")
    ap.add_argument("--tag", default=None, help="输出文件名前缀，默认 = 算例目录名")
    ap.add_argument("--label", default=None, help="图内的算例名（图例标题），默认 = --tag")
    a = ap.parse_args()

    df, n_raw = load_history(a.case_dir)
    if len(df) < 2:
        sys.exit("output.csv 里有效步太少（%d），暂不出图" % len(df))
    tag = a.tag or os.path.basename(os.path.normpath(a.case_dir))
    t_end = a.t_end if a.t_end else float(df["time"].max() * 1e9 * 1.04)
    os.makedirs(a.out_dir, exist_ok=True)

    fig, s, report = make_figure(df, a.nsym, t_end, a.label or tag)
    out = os.path.join(a.out_dir, "%s_history_pub.png" % tag)
    fig.savefig(out, dpi=300, bbox_inches="tight", pad_inches=0.3)
    plt.close(fig)

    lines = ["case            : %s" % tag,
             "output.csv rows : %d raw -> %d unique steps" % (n_raw, len(df)),
             "symmetry factor : x%d (wedge -> full target)" % a.nsym,
             "laser energy    : %.3f MJ (incident, full target)" % s["e_laser_MJ"],
             "absorbed frac   : %.4f (time-integrated)" % s["abs_frac"],
             "peak laser power: %.1f TW" % s["p_peak_TW"],
             "final E_int     : %.3f MJ   (%.1f%% of laser energy)"
             % (s["e_int_MJ"], 100 * s["e_int_MJ"] / max(s["e_laser_MJ"], 1e-300)),
             "final E_kin     : %.3f MJ   (%.1f%% of laser energy)"
             % (s["e_kin_MJ"], 100 * s["e_kin_MJ"] / max(s["e_laser_MJ"], 1e-300)),
             "max |E_ghost|   : %.3e J" % s["ghost_max_J"],
             "last step / time: %d / %.4f ns" % (s["steps"], s["t_end_ns"]),
             "dt range        : %.2f - %.2f ps" % (s["dt_min_ps"], s["dt_max_ps"]),
             "max ssi_pnodes  : %d" % s["ssi_pnodes_max"],
             "figure          : %s" % out] + report
    txt = "\n".join(lines) + "\n"
    with open(os.path.join(a.out_dir, "%s_history_summary.txt" % tag), "w",
              encoding="utf-8") as f:
        f.write(txt)
    print(txt, end="")
    return 0 if any(l.startswith("overlap-check: CLEAN") for l in report) else 2


if __name__ == "__main__":
    sys.exit(main())
