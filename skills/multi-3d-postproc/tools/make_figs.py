#!/usr/bin/env python3
"""从已完成的 MULTI-3D 球形腔算例生成三张诊断图（需同目录的 r94io.py）。

用法：python3 make_figs.py <算例目录> <输出目录>
读 B2e-09 / B6e-09 / B1e-08（径向分布、整靶温度散点）与 B0（初始网格截面），输出到 <输出目录>：
  py_profiles.png、py_scatter3d.png、py_grid_section.png
最初按 M3D_spherical_1G_25k 调试，图 3 的标注锚点也是按球形腔几何放的（见该处注释）。
"""
import sys, os, itertools


def _pkg_root(path):
    """模块文件所在的 site-packages / dist-packages 根目录。"""
    p = os.path.dirname(os.path.abspath(path))
    while p != os.path.dirname(p):
        if os.path.basename(p) in ('site-packages', 'dist-packages'):
            return p
        p = os.path.dirname(p)
    return None


def _escape_mixed_matplotlib():
    """本机可能同时装有两套 matplotlib（系统 dist-packages 与用户 site-packages）：若 matplotlib 与
    mpl_toolkits 来自不同的树，3D 投影导入会失败（No module named 'matplotlib.tri.triangulation'，
    2026-12-22 实录）——去掉用户 site-packages 重新执行自己（等价于 python3 -s）。"""
    if sys.flags.no_user_site:
        return
    import importlib.util as ilu
    m, t = ilu.find_spec('matplotlib'), ilu.find_spec('mpl_toolkits')
    if m and t and m.origin and t.origin and _pkg_root(m.origin) != _pkg_root(t.origin):
        sys.stderr.write('[make_figs] matplotlib 与 mpl_toolkits 不配套，改用系统 matplotlib（-s）重跑\n')
        os.execv(sys.executable, [sys.executable, '-s', os.path.abspath(__file__)] + sys.argv[1:])


_escape_mixed_matplotlib()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
for _f in ['/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc']:
    if os.path.exists(_f): fm.fontManager.addfont(_f)
from mpl_toolkits.mplot3d import Axes3D  # noqa
import r94io

CASE = sys.argv[1]; OUT = sys.argv[2]
os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({'font.family': ['Noto Sans CJK JP', 'DejaVu Sans'], 'axes.unicode_minus': False,
                     'font.size': 9, 'axes.labelsize': 10, 'legend.fontsize': 8, 'axes.linewidth': 0.8,
                     'xtick.direction': 'in', 'ytick.direction': 'in', 'savefig.dpi': 220, 'mathtext.fontset': 'dejavusans'})

def load(t):
    d, cn = r94io.load_case_dump(CASE, t)
    r = np.asarray(d['r'], float).reshape(-1, 3)
    return d, cn, r

# ---------- 图 1：径向分布 ----------
times = [2e-9, 6e-9, 10e-9]; cols = ['#1f77b4', '#d62728', '#2ca02c']
fig, ax = plt.subplots(1, 3, figsize=(10.2, 3.3))
for t, c in zip(times, cols):
    d, cn, r = load(t)
    rad = np.sqrt((r**2).sum(1))
    ax[0].scatter(rad, np.maximum(d['T'], 1e-3), s=1.2, c=c, lw=0, label=f't = {t*1e9:.0f} ns')
    ax[1].scatter(rad, np.maximum(d['Tr'], 1e-3), s=1.2, c=c, lw=0, label=f't = {t*1e9:.0f} ns')
    rc = r[cn - 1].mean(1) if cn.ndim == 1 else None
    rc = r[(np.asarray(cn).reshape(-1, 4) - 1)].mean(1)
    radc = np.sqrt((rc**2).sum(1))
    ax[2].scatter(radc, d['rho'], s=1.2, c=c, lw=0, label=f't = {t*1e9:.0f} ns')
titles = ['电子温度 $T_e$ (eV)', '辐射温度 $T_r$ (eV)', '密度 $\\rho$ (g/cm$^3$)']
ylims = [(5e-1, 1e4), (5e-1, 1e3), (1e-4, 2e2)]
for a, ti, yl in zip(ax, titles, ylims):
    a.set_yscale('log'); a.set_xlim(0, 0.75); a.set_ylim(*yl)
    a.set_xlabel('半径 $r$ (cm)'); a.set_title(ti); a.grid(alpha=0.25, lw=0.5); a.legend(loc='upper right' if ti.startswith('电子') else 'center left', markerscale=6)
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'py_profiles.png')); plt.close(fig)

# ---------- 图 2：三维温度散点（镜像成全球） ----------
d, cn, r = load(6e-9)
T = np.asarray(d['T'], float)
# 八面体对称群：带符号的坐标置换（48 个）
imgs = []
for perm in itertools.permutations(range(3)):
    for sg in itertools.product([1, -1], repeat=3):
        imgs.append((perm, sg))
def reflect(p):
    out = []
    for perm, sg in imgs:
        q = p[:, list(perm)] * np.array(sg)
        out.append(q)
    return np.vstack(out)
keep = T > 0.5
P = reflect(r[keep]); TT = np.tile(T[keep], len(imgs))
fig = plt.figure(figsize=(7.4, 5.4)); a = fig.add_subplot(111, projection='3d')
o = np.argsort(TT)
sct = a.scatter(P[o, 0], P[o, 1], P[o, 2], c=np.log10(TT[o]), s=1.2, lw=0, cmap='inferno', vmin=np.log10(0.5), vmax=3.7, depthshade=False)
a.set_xlim(-0.6, 0.6); a.set_ylim(-0.6, 0.6); a.set_zlim(-0.6, 0.6)
a.set_box_aspect((1, 1, 1)); a.view_init(elev=18, azim=-60)
a.set_xlabel('x (cm)'); a.set_ylabel('y (cm)'); a.set_zlabel('z (cm)')
a.tick_params(labelsize=7, pad=-1)
cb = fig.colorbar(sct, ax=a, shrink=0.75, pad=0.02); cb.set_label('$\\log_{10} T_e$  ($T_e$ in eV)')
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'py_scatter3d.png')); plt.close(fig)

# ---------- 图 3：初始网格在 x=0 对称面上的截面（真实网格边） ----------
d0, cn0, r0 = load(0)
cn0 = np.asarray(cn0).reshape(-1, 4) - 1
onplane = np.abs(r0[:, 0]) < 1e-9
edges = set()
for c in cn0:
    for i, j in itertools.combinations(range(4), 2):
        if onplane[c[i]] and onplane[c[j]]:
            edges.add((min(c[i], c[j]), max(c[i], c[j])))
edges = np.array(sorted(edges))
fig, ax = plt.subplots(1, 2, figsize=(10.2, 3.7))
ncell = len(cn0)          # 对称块内的四面体总数：从数据现算（1G_25k 24178、MG_130k 103263）
for a, lim, t in zip(ax, [(0, 0.75), (0, 0.13)], ['全域：$x=0$ 对称面上的网格（全块 %d 个四面体）' % ncell, '靶丸区放大（$r<0.13$ cm）']):
    for i, j in edges:
        a.plot(r0[[i, j], 2], r0[[i, j], 1], color='k', lw=0.35)
    a.set_xlim(*lim); a.set_ylim(*lim); a.set_aspect('equal')
    a.set_xlabel('$z$ (cm)'); a.set_ylabel('$y$ (cm)'); a.set_title(t, fontsize=9)
# 标注锚点按球形腔几何放（腔壁内缘 r≈0.57 cm、LEH 在 z≈0.52 cm、靶丸 r<0.13 cm），材料名取自这族算例
# （腔壁 U、靶丸 HDC/DT）；换靶型要改。文字加白底：网格密时黑字会压在网格线上看不清（MG_130k 实录）。
_box = dict(boxstyle='round,pad=0.15', fc='white', ec='none', alpha=0.85)
_arrow = dict(arrowstyle='->', lw=0.7)
ax[0].annotate('激光入射孔 (LEH)', xy=(0.525, 0.175), xytext=(0.27, 0.66), fontsize=8, bbox=_box, arrowprops=_arrow)
ax[0].annotate('腔壁 (U)', xy=(0.465, 0.313), xytext=(0.14, 0.52), fontsize=8, bbox=_box, arrowprops=_arrow)
ax[0].annotate('靶丸 (HDC/DT)', xy=(0.045, 0.045), xytext=(0.14, 0.10), fontsize=8, bbox=_box, arrowprops=_arrow)
ax[0].text(0.30, 0.335, '$z=y$ 对称面', rotation=45, fontsize=7, ha='center', va='bottom', bbox=_box)
ax[0].text(0.57, 0.02, '$z$ 轴', fontsize=7, ha='center', bbox=_box)
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'py_grid_section.png')); plt.close(fig)
print('ok')
